"""Explicit ordered items, independent expansion and mandatory stop barriers."""
import copy
import csv
import json
from pathlib import Path
import re
from .catalog import read_json
from .env_package import generate

def merge(base,patch):
    if not isinstance(patch,dict):return copy.deepcopy(patch)
    result=copy.deepcopy(base) if isinstance(base,dict) else {}
    for k,v in patch.items():result[k]=merge(result.get(k),v)
    return result

def expand(config):
    if set(config)-{'base','items','policy'}:raise ValueError('Unknown batch field')
    policy=config.get('policy',{})
    if set(policy)-{'cache','on_benchmark_failure'}:raise ValueError('Unknown batch policy')
    if policy.get('cache') not in ['clear','preserve']:raise ValueError('Choose cache=clear or preserve explicitly')
    if policy.get('on_benchmark_failure','continue') not in ['continue','stop']:raise ValueError('Invalid failure policy')
    names=set();items=[]
    if not isinstance(config['items'],list) or not config['items']:raise ValueError('Empty batch')
    for item in config['items']:
        if set(item)-{'name','patch'}:raise ValueError('Unknown item field')
        name=item['name']
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',name) or name in names:raise ValueError('Unsafe/duplicate item name')
        names.add(name);items.append((name,merge(config['base'],item.get('patch',{}))))
    return items,policy

def prepare(path,output):
    config=read_json(path);items,policy=expand(config);output=Path(output)
    if output.exists() and any(output.iterdir()):raise ValueError('Batch output must be new or empty')
    # Pre-validate/generate in temporary space, so an invalid later item cannot leave a runnable partial batch.
    import tempfile
    import shutil
    with tempfile.TemporaryDirectory() as temporary:
        tmp=Path(temporary);entries=[]
        for i,(name,cfg) in enumerate(items,1):
            key=f'{i:02d}_{name}';source=tmp/(key+'.json');source.write_text(json.dumps(cfg),encoding='utf-8')
            generate(source,tmp/key)
            from .workflow import plans
            plan=plans(source,output/key)
            (tmp/key/'execution_plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
            import shlex
            command='#!/usr/bin/env bash\nset -euo pipefail\ncd "$(cd "$(dirname "${BASH_SOURCE[0]}")/../benchmark" && pwd)"\nexec '+shlex.join(plan['benchmark']['argv'])+'\n'
            (tmp/key/'scripts/benchmark_owned.sh').write_text(command,encoding='utf-8')
            (tmp/key/'benchmark').mkdir()
            (tmp/key/'ownership').mkdir()
            entries.append({'name':name,'directory':key})
        output.mkdir(parents=True,exist_ok=True)
        for entry in entries:shutil.copytree(tmp/entry['directory'],output/entry['directory'])
    (output/'runtime').mkdir()
    shutil.copy2(Path(__file__).parent/'supervisor.py',output/'runtime/supervisor.py')
    state={'status':'prepared','policy':policy,'items':[dict(e,status='pending') for e in entries]}
    (output/'batch_input.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    save(output,state)
    return state

def save(output,state):
    output=Path(output);temp=output/'execution.json.tmp'
    temp.write_text(json.dumps(state,indent=2),encoding='utf-8');temp.replace(output/'execution.json')
    rows=[]
    for item in state['items']:
        p=output/item['directory']/'00_all_result.csv'
        if p.exists():
            with p.open(encoding='utf-8-sig',newline='') as f:row=next(csv.DictReader(f),{})
        else:row={}
        rows.append(dict(row,item=item['name'],status=item['status'],output_dir=str(output/item['directory'])))
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (output/'00_all_result.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def execute(output,backend):
    """Backend contract: preflight, clear_cache, start, bench, stop, verify_stopped.

    start must return per-item ownership; stop must accept only that ownership.
    Any stop/verification/cache/transport failure blocks every subsequent item.
    """
    output=Path(output);state=read_json(output/'execution.json')
    if state['status']!='prepared':raise ValueError('Only fresh prepared batches may execute; no implicit resume')
    backend.preflight(state,output)
    state['status']='running';save(output,state)
    for item in state['items']:
        directory=output/item['directory'];owned=None;stage='cache'
        try:
            if state['policy']['cache']=='clear':backend.clear_cache(directory)
            stage='start';item['status']='starting';save(output,state)
            owned=backend.start(directory)
            stage='bench';item['status']='testing';save(output,state)
            outcome=backend.bench(directory)
            item['status']='completed' if outcome=='completed' else 'failed'
        except Exception as error:
            item['status']='blocked';item['error']=str(error);state['status']='blocked'
        finally:
            # Backend must retain ownership of partial starts even if start raised.
            try:
                backend.stop(directory,owned)
                backend.verify_stopped(directory)
            except Exception as error:
                item['status']='blocked';item['stop_error']=str(error);state['status']='blocked'
            save(output,state)
        if state['status']=='blocked':break
        if item['status']=='failed' and state['policy'].get('on_benchmark_failure','continue')=='stop':
            state['status']='stopped';break
    if state['status']=='running':state['status']='completed' if all(i['status']=='completed' for i in state['items']) else 'completed_with_failures'
    save(output,state)
    return state
