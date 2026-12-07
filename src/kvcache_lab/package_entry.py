"""Standalone generated-package entry; manual and batch execution share this code."""
import json
from pathlib import Path
import sys
import hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'framework'))
from kvcache_lab.distributed import Backend
from kvcache_lab.catalog import read_json

def main():
    action=sys.argv[1];cfg=read_json(ROOT/'package.json')
    # Validate immutable generated assets before starting or testing, not before cleanup.
    if action in ['start','bench']:
        for name,digest in cfg['asset_hashes'].items():
            if hashlib.sha256((ROOT.parent/name).read_bytes()).hexdigest()!=digest:raise ValueError('Generated asset changed: '+name)
    for name in ['env','log','benchmark']:
        link=ROOT/name
        target=ROOT.parent/name
        if link.is_symlink():
            if link.resolve()!=target.resolve():raise ValueError('Unsafe internal path mapping')
        elif link.exists():raise ValueError('Internal mapping path collision: '+name)
        else:link.symlink_to('../'+name,target_is_directory=True)
    b=Backend(cfg['controller'],cfg['container'],ROOT,cfg['cache_root'])
    manifest=read_json(ROOT/'manifest.json')
    def restore():
        for id,f in manifest['files'].items():
            p=ROOT/'ownership'/(id+'.json')
            if p.exists():b.active[id]={'host':f['target']['host'],'path':str(ROOT),'state':'started','record':read_json(p)}
        benchmarks=cfg.get('benchmarks',[{'id':'benchmark_owned','test':{'execution':{'host':cfg['benchmark_host']}}}])
        for entry in benchmarks:
            identity=entry['id'];p=ROOT/'ownership'/(identity+'.json')
            if p.exists():b.active[identity]={'host':entry['test']['execution']['host'],'path':str(ROOT),'state':'started','record':read_json(p)}
    record=ROOT/'actions.jsonl'
    def log(status,**kw):
        import datetime
        with record.open('a',encoding='utf-8') as out:out.write(json.dumps({'action':action,'status':status,'time':datetime.datetime.now().astimezone().isoformat(),**kw})+'\n')
    try:
        log('begin')
        if action=='start':
            if any((ROOT/'ownership').glob('*.json')):raise ValueError('Previously started package cannot be restarted; generate a new output directory')
            b.preflight({'items':[{'directory':'.'}]},ROOT)
            b.start(ROOT)
        elif action=='stop':
            restore();b.stop(ROOT,dict(b.active));b.verify_stopped(ROOT)
        elif action=='bench':
            restore()
            if not b.active:raise ValueError('No owned services for this package')
            if 'benchmarks' in cfg:
                from kvcache_lab.multi_benchmark import execute
                code=execute(ROOT,cfg,b,manifest)
                log('completed' if code==0 else 'failed')
                return code
            for id,x in b.active.items():b.supervisor(x['host'],'status',ROOT,id)
            outcome=b.bench(ROOT)
            # Move summary into public output; raw evidence remains in public benchmark.
            summary=ROOT/'00_all_result.csv'
            if summary.exists():summary.replace(ROOT.parent/'00_all_result.csv')
            log(outcome)
            return 0 if outcome=='completed' else 2
        elif action=='clear':
            if cfg['cache_policy']!='clear':raise ValueError('This package did not authorize clear policy')
            b.verify_stopped(ROOT);b.clear_cache(ROOT)
        else:raise ValueError('Unknown action')
        log('completed');return 0
    except Exception as error:
        log('failed',error=str(error));raise

if __name__=='__main__':raise SystemExit(main())
