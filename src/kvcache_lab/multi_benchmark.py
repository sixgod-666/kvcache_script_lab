"""Ordered workloads sharing one owned service lifecycle."""
import csv
import json
from pathlib import Path


def save(root,state):
    p=root/'benchmark_state.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2),encoding='utf-8');tmp.replace(p)
    rows=[]
    for entry in state['benchmarks']:
        directory=root/'benchmark'/entry['directory'];r={}
        summary=directory/'00_all_result.csv'
        if summary.exists():
            with summary.open(encoding='utf-8-sig',newline='') as f:r=next(csv.DictReader(f),{})
        rows.append(dict(r,benchmark_name=entry['name'],benchmark_status=entry['status'],
                         benchmark_directory='benchmark/'+entry['directory'],error=entry.get('error','')))
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (root.parent/'00_all_result.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def health(backend,root,manifest):
    for id,record in manifest['files'].items():
        target=record['target'];host=target['host']
        if id not in backend.active:raise RuntimeError('Missing owned service: '+id)
        backend.supervisor(host,'status',root,id)
        backend.probe(host,target['service_ip'],target['port'],id.startswith(('prefill_','router_')))


def execute(root,cfg,backend,manifest):
    root=Path(root);p=root/'benchmark_state.json';state=json.loads(p.read_text())
    if state['status']!='prepared':raise ValueError('Benchmarks already submitted; generate a new package, do not replay')
    state['status']='running';save(root,state)
    for plan,entry in zip(cfg['benchmarks'],state['benchmarks']):
        try:
            health(backend,root,manifest)
            entry['status']='running';save(root,state)
            result=backend.bench(root,benchmark=plan)
            # bench removes its ownership from the active map only after verified exit.
            if plan['id'] in backend.active:raise RuntimeError('Benchmark process cleanup unresolved')
            health(backend,root,manifest)
            entry['status']='completed' if result=='completed' else 'failed'
        except Exception as error:
            entry['status']='blocked';entry['error']=str(error);state['status']='blocked';save(root,state)
            # Raising marks the outer service lifecycle as unsafe rather than an ordinary failed workload.
            raise
        save(root,state)
        if entry['status']=='failed' and cfg.get('on_benchmark_failure','continue')=='stop':
            state['status']='stopped';save(root,state);return 2
    state['status']='completed' if all(x['status']=='completed' for x in state['benchmarks']) else 'completed_with_failures'
    save(root,state)
    return 0 if state['status']=='completed' else 2
