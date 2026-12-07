"""Public configuration references and compact executable output packages."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from .catalog import ROOT,read_json,resolve
from .env_package import generate
from .workflow import plans


def dump(path,obj):path.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def references(path,root=ROOT):
    batch=read_json(path)
    if set(batch)!={'policy','items'}:raise ValueError('Reference batch accepts policy/items only; no inline patches')
    if 'cache' in batch['policy'] and batch['policy']['cache'] not in ['clear','preserve']:raise ValueError('Choose explicit cache policy')
    if set(batch['policy'])-{'cache','on_benchmark_failure'}:raise ValueError('Unknown policy')
    if batch['policy'].get('on_benchmark_failure','continue') not in ['continue','stop']:raise ValueError('Bad failure policy')
    names=set();outputs=[];items=[]
    for item in batch['items']:
        multi = 'benchmarks' in item
        expected={'name','service_config','cache','benchmarks','output_dir'} if multi else {'name','service_config','workload_config','output_dir'}
        if set(item)!=expected:raise ValueError('Invalid item fields; do not mix workload_config and benchmarks or use inline patches')
        cache=item['cache'] if multi else batch['policy'].get('cache')
        if cache not in ['clear','preserve']:raise ValueError('Each item needs explicit cache=clear/preserve')
        if multi and 'cache' in batch['policy']:raise ValueError('New schema cache belongs to each item, not policy')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',item['name']) or item['name'] in names:raise ValueError('Unsafe/duplicate name')
        names.add(item['name']);out=Path(item['output_dir']).absolute()
        if any(out==x or out.is_relative_to(x) or x.is_relative_to(out) for x in outputs):raise ValueError('Overlapping output directories')
        if out.exists() and any(out.iterdir()):raise ValueError('Output already used')
        outputs.append(out)
        s=resolve(root,item['service_config']);service=read_json(s)
        if 'test' in service:raise ValueError('service_config must not contain test')
        workloads=item['benchmarks'] if multi else [{'name':'benchmark','workload_config':item['workload_config']}]
        if not isinstance(workloads,list) or not workloads:raise ValueError('benchmarks must be nonempty list')
        seen=set();entries=[]
        for entry in workloads:
            if set(entry)!={'name','workload_config'}:raise ValueError('Benchmark requires name/workload_config only')
            name=entry['name']
            if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',name) or name in seen:raise ValueError('Unsafe/duplicate benchmark name')
            seen.add(name);w=resolve(root,entry['workload_config']);workload=read_json(w)
            if set(workload)!={'test'}:raise ValueError('Workload must contain test only')
            entries.append(dict(entry,test=workload['test'],workload_sha256=digest(w)))
        cfg=copy.deepcopy(service);cfg['test']=entries[0]['test']
        sources={'service_config':item['service_config'],'service_sha256':digest(s)}
        if multi:sources['benchmarks']=entries
        else:sources.update(workload_config=entries[0]['workload_config'],workload_sha256=entries[0]['workload_sha256'])
        items.append((dict(item,cache=cache),out,cfg,sources))
    if not items:raise ValueError('Empty reference batch')
    return batch,items

def package(config,output,sources,policy,root=ROOT):
    output=Path(output)
    if output.exists() and any(output.iterdir()):raise ValueError('Output must be empty')
    # Generate in temporary space before committing the package.
    with tempfile.TemporaryDirectory() as temp:
        t=Path(temp);source=t/'config.json';dump(source,config)
        generate(source,t/'pack',root)
        data=t/'pack';plan=plans(source,output/'.internal')
        internal=data # Contents will become .internal, public env is moved out separately.
        dump(internal/'execution_plan.json',plan)
        (internal/'ownership').mkdir()
        shutil.copy2(Path(__file__).parent/'supervisor.py',internal/'runtime/supervisor.py')
        # Freeze framework source needed by the standalone entry. No developer checkout dependency.
        shutil.copytree(Path(__file__).parent,internal/'framework/kvcache_lab',ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy2(Path(__file__).parent/'package_entry.py',internal/'entry.py')
        b=plan['benchmark'];e=b['execution']
        controller=config['deployment']['router']['host'];container=config['deployment'].get('default_container')
        if not container:raise ValueError('Compact distributed package requires explicit default_container')
        settings={'controller':controller,'container':container,'cache_root':'/mnt/DFS_test4/yb_space/dfs_300B_14' if policy['cache']=='clear' else None,'cache_policy':policy['cache'],'benchmark_host':e['host']}
        import shlex
        command='#!/usr/bin/env bash\nset -euo pipefail\ncd "$(cd "$(dirname "${BASH_SOURCE[0]}")/../benchmark" && pwd)"\nexec '+shlex.join(b['argv'])+'\n'
        (internal/'scripts/benchmark_owned.sh').write_bytes(command.encode())
        output.mkdir(parents=True,exist_ok=True)
        shutil.copytree(internal,output/'.internal')
    shutil.move(str(output/'.internal/env'),str(output/'env'))
    (output/'.internal/log').rmdir()
    (output/'log').mkdir();(output/'benchmark').mkdir()
    dump(output/'config.json',{'effective':config,'references':sources,'policy':policy})
    if 'benchmarks' in sources:
        from .benchmarking.long_doc import build
        settings['benchmarks']=[]
        for index,entry in enumerate(sources['benchmarks'],1):
            directory=f"{index:02d}_{entry['name']}";identity='benchmark_'+directory
            bench_plan=build(entry['test'],config['deployment'])
            record={'name':entry['name'],'id':identity,'directory':directory,'test':entry['test'],'plan':bench_plan}
            settings['benchmarks'].append(record)
            (output/'benchmark'/directory).mkdir()
            command='#!/usr/bin/env bash\nset -euo pipefail\ncd "$(cd "$(dirname "${BASH_SOURCE[0]}")/../benchmark/'+directory+'" && pwd)"\nexec '+shlex.join(bench_plan['argv'])+'\n'
            (output/'.internal/scripts'/(identity+'.sh')).write_bytes(command.encode())
        settings['on_benchmark_failure']=policy.get('on_benchmark_failure','continue')
        dump(output/'.internal/benchmark_state.json',{'status':'prepared','benchmarks':[{'name':x['name'],'directory':x['directory'],'status':'not_run'} for x in settings['benchmarks']]})
    for id,record in read_json(output/'.internal/manifest.json')['files'].items():
        p=output/'env'/(id+'.sh')
        summary='\n# Effective CLI (read-only summary; edit public config and generate a NEW package):\n'
        summary+=''.join('# '+k+' = '+json.dumps(v,ensure_ascii=False)+'\n' for k,v in record['cli'].items())
        with p.open('a',encoding='utf-8',newline='\n') as f:f.write(summary)
    for filename,action in [('start_all.sh','start'),('stop_all.sh','stop'),('benchmark.sh','bench')]:
        script='#!/usr/bin/env bash\nset -euo pipefail\nHERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\nexec python3 -I "$HERE/.internal/entry.py" '+action+'\n'
        p=output/filename;p.write_bytes(script.encode());p.chmod(0o755)
    settings['asset_hashes']={p.relative_to(output).as_posix():digest(p) for p in output.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name != 'benchmark_state.json'}
    dump(output/'.internal/package.json',settings)
    return {'name':output.name,'output_dir':str(output),'status':'prepared','references':sources}

def prepare(batch_path,state_directory,root=ROOT):
    batch,items=references(batch_path,root)
    state_directory=Path(state_directory)
    if state_directory.exists() and any(state_directory.iterdir()):raise ValueError('Batch state directory already used')
    for _,out,_,_ in items:
        if out==state_directory or out.is_relative_to(state_directory) or state_directory.is_relative_to(out):
            raise ValueError('Batch state directory must not overlap item outputs')
    # Validate every config/plan first; avoid a late schema error after first output is committed.
    from .catalog import load_experiment
    with tempfile.TemporaryDirectory() as tmp:
        for i,(_,out,cfg,_) in enumerate(items):
            p=Path(tmp)/f'{i}.json';dump(p,cfg);load_experiment(p,root);plans(p,out/'.internal')
            from .benchmarking.long_doc import build
            sources=items[i][3]
            for entry in sources.get('benchmarks',[]):build(entry['test'],cfg['deployment'])
    state_directory.mkdir(parents=True,exist_ok=True)
    state={'status':'prepared','policy':batch['policy'],'items':[]}
    for item,out,cfg,sources in items:
        policy=dict(batch['policy'],cache=item['cache'])
        record=package(cfg,out,sources,policy,root);record['name']=item['name'];record['cache']=item['cache'];state['items'].append(record)
    dump(state_directory/'batch_input.json',batch);dump(state_directory/'execution.json',state)
    return state

def execute(state_directory):
    state_directory=Path(state_directory);state=read_json(state_directory/'execution.json')
    if state['status']!='prepared':raise ValueError('Do not replay an existing execution')
    def save():
        dump(state_directory/'execution.json',state)
        rows=[]
        for item in state['items']:
            p=Path(item['output_dir'])/'00_all_result.csv';item_rows=[]
            if p.exists():
                with p.open(encoding='utf-8-sig',newline='') as f:item_rows=list(csv.DictReader(f))
            if not item_rows:
                settings=read_json(Path(item['output_dir'])/'.internal/package.json')
                item_rows=[{'benchmark_name':x['name'],'benchmark_status':'not_run'} for x in settings.get('benchmarks',[])] or [{}]
            rows.extend(dict(r,name=item['name'],status=item['status'],output_dir=item['output_dir']) for r in item_rows)
        fields=list(dict.fromkeys(k for r in rows for k in r))
        with (state_directory/'00_all_result.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    state['status']='running';save()
    for item in state['items']:
        out=Path(item['output_dir']);began=False
        def action(name):
            with (out/'log/controller.log').open('ab') as stream:
                return subprocess.run(['bash',str(out/name)],stdout=stream,stderr=subprocess.STDOUT).returncode
        try:
            if item.get('cache',state['policy'].get('cache'))=='clear':
                with (out/'log/controller.log').open('ab') as stream:
                    r=subprocess.run(['python3','-I',str(out/'.internal/entry.py'),'clear'],stdout=stream,stderr=subprocess.STDOUT)
                if r.returncode:raise RuntimeError('Cache precondition/clear failed; inspect controller.log')
            item['status']='starting';save();began=True
            if action('start_all.sh'):raise RuntimeError('start_all failed')
            item['status']='testing';save()
            code=action('benchmark.sh')
            if code not in (0,2):raise RuntimeError('Benchmark orchestration/health failed; pause later items')
            item['status']='completed' if code==0 else 'failed'
        except Exception as error:item['status']='blocked';item['error']=str(error);state['status']='blocked'
        finally:
            if began and action('stop_all.sh'):
                item['status']='blocked';state['status']='blocked';item['stop_error']='stop_all failed; no next item'
            save()
        if state['status']=='blocked':break
        if item['status']=='failed' and state['policy'].get('on_benchmark_failure','continue')=='stop':state['status']='stopped';break
    if state['status']=='running':state['status']='completed' if all(i['status']=='completed' for i in state['items']) else 'completed_with_failures'
    save();return state
