"""Controller runs on the approved P host. Container ownership is verified inside each node.
No jsc credentials or automated bootstrap/upload are handled by this module.
"""
import json
from pathlib import Path
import shlex
import socket
import subprocess
import time
from .catalog import read_json
from .results.long_doc import summarize

ALLOWED_CACHE='/mnt/DFS_test4/yb_space/dfs_300B_14'

class Backend:
    def __init__(self,controller,container,package_root,cache_policy_root=None):
        self.controller=controller;self.container=container;self.root=Path(package_root).resolve()
        self.cache_root=cache_policy_root;self.active={}
    def call(self,host,argv,timeout=60):
        inner=['docker','exec',self.container,*map(str,argv)]
        if host==self.controller:command=inner
        else:command=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','root@'+host,shlex.join(inner)]
        r=subprocess.run(command,capture_output=True,text=True,timeout=timeout)
        if r.returncode:raise RuntimeError('Remote command failed (not automatically replayed): '+r.stderr[-3000:]+r.stdout[-3000:])
        return r.stdout
    def supervisor(self,host,action,path,id):
        cmd=['python3','-I',str(self.root/'runtime/supervisor.py'),action,'--record',str(path/'ownership'/(id+'.json'))]
        if action=='start':cmd+=['--script',str(path/'scripts'/(id+'.sh')),'--log',str(path/'log'/(id+'.stdout.log'))]
        return json.loads(self.call(host,cmd))
    def probe(self,host,ip,port,http=False):
        if http:
            code='import urllib.request; r=urllib.request.build_opener(urllib.request.ProxyHandler({})).open('+repr(f'http://{ip}:{port}/v1/models')+',timeout=3); assert r.status==200'
        else:code='import socket; s=socket.create_connection(('+repr(ip)+','+str(port)+'),3);s.close()'
        self.call(host,['python3','-I','-c',code],10)
    def preflight(self,state,output):
        if self.root!=Path(output).resolve():raise ValueError('Backend root/output mismatch')
        for item in state['items']:
            p=Path(output)/item['directory'];m=read_json(p/'manifest.json')
            if not (self.root/'runtime/supervisor.py').is_file():raise ValueError('Supervisor missing; approved explicit deployment required')
            for id,f in m['files'].items():
                host=f['target']['host']
                if f['target'].get('container') != self.container:
                    raise ValueError('This experimental backend requires every target to use the explicitly selected same container')
                code='from pathlib import Path; assert Path('+repr(str(p/'scripts'/(id+'.sh')))+').is_file(); assert Path('+repr(str(p/'runtime/argv_patch.py'))+').is_file()'
                self.call(host,['python3','-I','-c',code])
        # Detect any initial service conflict; never adopt historical services automatically.
        first=Path(output)/state['items'][0]['directory'];m=read_json(first/'manifest.json')
        for f in m['files'].values():
            t=f['target']
            code='import socket;s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('+repr(t['service_ip'])+','+str(t['port'])+'));s.close()'
            self.call(t['host'],['python3','-I','-c',code])
    def clear_cache(self,path):
        if self.active:raise RuntimeError('Cache clear while services active is forbidden')
        if self.cache_root!=ALLOWED_CACHE:raise ValueError('Only exact authorized cache root is supported')
        code='''from pathlib import Path
import shutil,json
p=Path(ROOT)
if p.is_symlink() or str(p.resolve())!=ROOT or not p.is_dir():raise ValueError('Cache target unresolved/unsafe')
entries=list(p.iterdir())
for x in entries:
 if x.is_symlink() or x.is_file():x.unlink()
 elif x.is_dir():shutil.rmtree(x)
 else:raise ValueError('Unexpected cache entry')
print(json.dumps({'root':str(p),'removed_entries':len(entries),'remaining':len(list(p.iterdir()))}))
'''
        result=self.call(self.controller,['python3','-I','-c','ROOT='+repr(self.cache_root)+'\n'+code],120)
        (Path(path)/'cache_cleanup.json').write_text(result,encoding='utf-8')
    def start(self,path):
        path=Path(path);manifest=read_json(path/'manifest.json');(path/'ownership').mkdir(exist_ok=True)
        self.active={}
        for role in ['master','store','model','router']:
            ids=[id for id in manifest['files'] if ('model' if id.startswith(('prefill_','decode_')) else id.split('_')[0])==role]
            for id in ids:
                t=manifest['files'][id]['target'];host=t['host']
                # Register attempted start before call; unknown remote outcome blocks cleanup/retry.
                self.active[id]={'host':host,'path':str(path),'state':'unknown'}
                rec=self.supervisor(host,'start',path,id);self.active[id].update(state='started',record=rec)
            deadline=time.monotonic()+1800
            pending=set(ids)
            while pending:
                for id in list(pending):
                    x=self.active[id];self.supervisor(x['host'],'status',path,id)
                    t=manifest['files'][id]['target']
                    try:self.probe(x['host'],t['service_ip'],t['port'],id.startswith(('prefill_','router_')))
                    except (RuntimeError,subprocess.TimeoutExpired):continue
                    pending.remove(id)
                if pending:
                    if time.monotonic()>deadline:raise TimeoutError('Readiness timeout: '+','.join(pending))
                    time.sleep(3)
        (path/'owned_started.json').write_text(json.dumps(self.active,indent=2),encoding='utf-8')
        return dict(self.active)
    def bench(self,path,benchmark=None):
        path=Path(path)
        if benchmark is None:
            plan=read_json(path/'execution_plan.json')['benchmark'];cfg=read_json(path/'inputs/config.json');test=cfg['test']
            benchmark_id='benchmark_owned';result_dir=path/'benchmark';summary_root=path
        else:
            plan=benchmark['plan'];test=benchmark['test'];benchmark_id=benchmark['id']
            result_dir=path/'benchmark'/benchmark['directory'];summary_root=result_dir
            if not result_dir.is_dir():raise ValueError('Prepared benchmark result directory missing')
        host=test['execution']['host'];argv=plan['argv'];tool=test['execution']['tool_path']
        code='import hashlib;from pathlib import Path;assert hashlib.sha256(Path('+repr(tool)+').read_bytes()).hexdigest()=='+repr(test['execution']['tool_sha256'])
        self.call(host,['python3','-I','-c',code])
        (path/'benchmark').mkdir(exist_ok=True)
        # Execute benchmark via the same owned session protocol as services.
        if not (path/'scripts'/(benchmark_id+'.sh')).is_file():raise ValueError('Prepared benchmark script missing; do not regenerate active packages')
        self.active[benchmark_id]={'host':host,'path':str(path),'state':'unknown'}
        started=self.supervisor(host,'start',path,benchmark_id);self.active[benchmark_id].update(state='started',record=started)
        deadline=time.monotonic()+plan['timeout_seconds']
        exit_path=str(path/'ownership'/(benchmark_id+'.json'))+'.exit'
        while True:
            code='from pathlib import Path; p=Path('+repr(exit_path)+'); print(p.read_text().strip() if p.exists() else "pending")'
            status=self.call(host,['python3','-I','-c',code]).strip()
            if status!='pending':
                outcome={'returncode':int(status),'timed_out':False};break
            if time.monotonic()>deadline:
                self.supervisor(host,'stop',path,benchmark_id);outcome={'returncode':None,'timed_out':True};break
            self.supervisor(host,'status',path,benchmark_id)
            time.sleep(2)
        # Shared output mount is an explicit precondition; no implicit result download.
        if benchmark is not None:
            stopped=self.supervisor(host,'stop',path,benchmark_id)
            self.active.pop(benchmark_id)
            # summarize expects benchmark/ under a root. Optional directory allows no extra nesting.
        source=path/'log'/(benchmark_id+'.stdout.log')
        (result_dir/'stdout.log').write_bytes(source.read_bytes())
        row=summarize(summary_root,outcome,benchmark_dir=result_dir if benchmark is not None else None)
        (summary_root/'execution.json').write_text(json.dumps({'benchmark':outcome,'validity':row['validity']}),encoding='utf-8')
        return 'completed' if row['validity']=='valid' else 'failed'
    def stop(self,path,owned):
        records={}
        for id,x in reversed(list(self.active.items())):
            if x['state']=='unknown':raise RuntimeError('Unknown start outcome; inspect before stop: '+id)
            records[id]=self.supervisor(x['host'],'stop',path,id)
        (Path(path)/'owned_stopped.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
        self.active={}
    def verify_stopped(self,path):
        if self.active:raise RuntimeError('Unresolved active ownership')
        manifest=read_json(Path(path)/'manifest.json')
        for f in manifest['files'].values():
            t=f['target'];code='import socket;s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('+repr(t['service_ip'])+','+str(t['port'])+'));s.close()'
            self.call(t['host'],['python3','-I','-c',code])
