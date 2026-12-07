"""Offline env-package backend for the reviewed Spark cookbook only."""
import difflib
import hashlib
import json
from pathlib import Path
import re
import shlex
from .catalog import ROOT,load_experiment
from .overrides import validate,effective,apply
from .deployment import render

SOURCE='source "${KVCACHE_INSTANCE_ENV:?instance env required}"\n'
HOOK='''# Apply literal CLI changes; auxiliary failure must stop before service launch.
_patch_file=$(mktemp)
if ! python3 -I "$KVCACHE_PACKAGE_ROOT/runtime/argv_patch.py" "$KVCACHE_INSTANCE_PARAMS" -- "${SERVER_ARGS[@]}" > "$_patch_file"; then
  rm -f "$_patch_file"
  exit 2
fi
mapfile -d '' -t SERVER_ARGS < "$_patch_file"
rm -f "$_patch_file"
'''

def template(original,role):
    s=original
    if s.count('cd "$SCRIPT_DIR"')!=1:raise ValueError('Expected reviewed script directory anchor')
    s=s.replace('cd "$SCRIPT_DIR"','cd "$SCRIPT_DIR"\n'+SOURCE,1)
    if role in ['prefill','decode']:
        if s.count('SERVER_ARGS=(')!=1:raise ValueError('Expected one SERVER_ARGS')
        s=s.replace('SERVER_ARGS=(',SOURCE+'SERVER_ARGS=(',1)
        anchor='exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"'
        if s.count(anchor)!=1:raise ValueError('Expected reviewed model launch')
        s=s.replace(anchor,HOOK+anchor,1)
    else:
        marker='exec mooncake_master' if role=='master' else 'exec env -u MC_FORCE_TCP -u LD_PRELOAD mooncake_client'
        at=s.index(marker);s=s[:at]+SOURCE+s[at:]
        # Known master/client argv become an array once, independent of instance.
        lines=s.splitlines(True);start=next(i for i,x in enumerate(lines) if x.startswith(marker))
        end=start
        while lines[end].rstrip().endswith('\\'):end+=1
        command=''.join(lines[start:end+1]);redirect=command.index('2>&1 | tee')
        body=command[:redirect].replace('\\\n','\n').strip()
        body=body[len('exec '):].strip()
        executable='mooncake_master' if role=='master' else 'env -u MC_FORCE_TCP -u LD_PRELOAD mooncake_client'
        args=body[len(executable):].strip()
        replacement='SERVER_ARGS=(\n'+args+'\n)\n'+HOOK+'exec '+executable+' "${SERVER_ARGS[@]}" '+command[redirect:]
        s=''.join(lines[:start])+replacement+''.join(lines[end+1:])
    return s

def instance_env(role,target,d,group=None):
    master=d['master'];values={}
    if role=='master':
        values.update(NODE_IP=target['service_ip'],MASTER_BIND_HOST=target['service_ip'],MASTER_PORT=master['port'],MASTER_METRICS_PORT=master['metrics_port'],METADATA_BIND_HOST=master['service_ip'],METADATA_PORT=master['metadata_port'])
    elif role=='store':
        values.update(NODE_IP=target['service_ip'],MASTER_HOST=master['service_ip'],MASTER_PORT=master['port'],METADATA_PORT=master['metadata_port'],STORE_BIND_HOST=target['service_ip'],STORE_PORT=target['port'],STORE_HTTP_PORT=target['http_port'])
    else:
        members=sorted(group['members'],key=lambda m:m['rank'])
        values.update(LOCAL_IP=target['service_ip'],P_IP=target['service_ip'] if role=='prefill' else next(g for g in d['groups'] if g['role']=='prefill')['members'][0]['service_ip'],NODE_RANK=target['rank'],NNODES=len(members),MASTER_IP=members[0]['service_ip'],PORT=target['port'],DIST_PORT=group['dist_port'],DIST_INIT_ADDR=members[0]['service_ip']+':'+str(group['dist_port']))
        values[group['device_env']]=','.join(map(str,target['device_ids']))
        if role=='prefill':values['BOOTSTRAP_PORT']=target['bootstrap_port']
        else:
            for i,m in enumerate(members):values['D'+str(i)+'_IP']=m['service_ip']
        values.update(MOONCAKE_MASTER=master['service_ip']+':'+str(master['port']),MOONCAKE_TE_META_DATA_SERVER='http://'+master['service_ip']+':'+str(master['metadata_port'])+'/metadata',MOONCAKE_LOCAL_HOSTNAME=target['service_ip'],MOONCAKE_MASTER_METRICS_PORT=master['metrics_port'])
        # Values derived before/after role defaults must agree with selected interface.
        values['SGLANG_HOST_IP']=target['service_ip']
        values['NO_PROXY']=','.join(dict.fromkeys(['localhost','127.0.0.1']+[m['service_ip'] for g in d['groups'] for m in g['members']]))
        values['no_proxy']=values['NO_PROXY']
    return {k:str(v) for k,v in values.items()}

def generate(config,output,root=ROOT):
    exp,d,overlay,scripts,meta=load_experiment(config,root)
    if 'groups' not in d:raise ValueError('env-package requires groups deployment')
    overrides=exp.get('overrides',{});validate(overrides,d['groups'])
    files={};manifest={'mode':'env-package','status':'PREVIEW_NOT_DEPLOYMENT_VALIDATED','files':{},'warnings':['No service execution; Docker and multi-host execution remain unsupported','DFS root unresolved unless explicitly replaced in input','Role templates require Bash mapfile -d and Python3 standard library','Raw baseline never modified; templates contain explicit hooks']}
    def add(path,text):files[path]=text.encode() if isinstance(text,str) else text
    def js(path,value):add(path,json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    add('env/common.sh','#!/usr/bin/env bash\n# Common values intentionally empty; per-instance values are explicit.\n')
    add('runtime/argv_patch.py',(Path(__file__).parent/'argv_patch.py').read_bytes())
    expanded=[(r+'_0',r,r,d[r],None) for r in ['master','store','router']]
    expanded += [(g['role']+'_'+g['id']+'_rank'+str(m['rank']),g['role'],g['baseline_script'],m,g) for g in d['groups'] for m in sorted(g['members'],key=lambda m:m['rank'])]
    for id,role,name,target,group in expanded:
        original=scripts[name][1];add('baseline/'+name+'.sh',original)
        if role=='router':
            templ=render(original,role,id,d)
            # Router is a generated topology artifact, not an unmodified model script.
            add('templates/'+name+'.sh',templ);values={};cli={};sources=[]
        else:
            templ=template(original,role)
            block,sources=effective(overrides,role,group['id'],id) if group else ({'env':{},'cli':{}},[])
            # Reuse reviewed conflict checks before emitting the parameter pack.
            if group:apply(original,block)
            values=dict(overlay['roles'].get(role,{}).get('env',{}));values.update(instance_env(role,target,d,group));values.update(block['env'])
            cli={k:(True if role=='prefill' and v.lower()=='true' else v) for k,v in overlay['roles'].get(role,{}).get('cli',{}).items()}
            cli.update(block['cli'])
            for k in values:
                if re.search(r'^\s*readonly\s+.*\b'+re.escape(k)+r'\b', original, re.M):
                    raise ValueError('env-package cannot reassign readonly baseline variable: '+k)
                if re.search(r'^\s*unset\s+.*\b'+re.escape(k)+r'\b',original,re.M):raise ValueError('Baseline unset conflicts with '+k)
            add('templates/'+name+'.sh',templ)
        env='#!/usr/bin/env bash\n'+''.join('export '+k+'='+shlex.quote(v)+'\n' for k,v in values.items())
        env+='export LOG_DIR="${KVCACHE_PACKAGE_ROOT}/log/'+id+'"\n'
        add('env/'+id+'.sh',env);js('params/'+id+'.json',cli)
        wrapper='#!/usr/bin/env bash\nset -euo pipefail\nexport KVCACHE_PACKAGE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"\n'
        wrapper+='export KVCACHE_INSTANCE_ENV="$KVCACHE_PACKAGE_ROOT/env/'+id+'.sh"\nexport KVCACHE_INSTANCE_PARAMS="$KVCACHE_PACKAGE_ROOT/params/'+id+'.json"\n'
        wrapper+='source "$KVCACHE_PACKAGE_ROOT/env/common.sh"\nsource "$KVCACHE_INSTANCE_ENV"\nexec bash "$KVCACHE_PACKAGE_ROOT/templates/'+name+'.sh" "$@"\n'
        add('scripts/'+id+'.sh',wrapper)
        add('diffs/'+name+'.diff',''.join(difflib.unified_diff(original.splitlines(True),templ.splitlines(True),fromfile='baseline/'+name,tofile='templates/'+name)))
        manifest['files'][id]={'template':name,'target':target,'env':values,'cli':cli,'override_sources':sources,'baseline_sha256':hashlib.sha256(original.encode()).hexdigest()}
    js('inputs/config.json',json.loads(Path(config).read_text(encoding='utf-8')));js('inputs/overlay.json',overlay)
    manifest['sha256']={p:hashlib.sha256(b).hexdigest() for p,b in files.items()};js('manifest.json',manifest)
    output=Path(output)
    if output.exists() and any(output.iterdir()):raise ValueError('Output must be new or empty')
    for path,data in files.items():
        p=output/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    (output/'log').mkdir(exist_ok=True)
    return manifest
