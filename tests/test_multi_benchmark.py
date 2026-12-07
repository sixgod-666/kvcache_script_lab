import copy,csv,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
R=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from kvcache_lab import compact,multi_benchmark

class Backend:
 def __init__(self,fail=False,broken=False):self.active={'prefill_p0_rank0':{}};self.calls=[];self.fail=fail;self.broken=broken
 def supervisor(self,*args):self.calls.append(('status',args[-1]));return {}
 def probe(self,*args):
  if self.broken and any(x[0]=='bench' for x in self.calls):raise RuntimeError('service broken')
 def bench(self,root,benchmark=None):
  self.calls.append(('bench',benchmark['id']))
  p=root/'benchmark'/benchmark['directory']/'00_all_result.csv'
  with p.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=['validity','query_input_throughput_tok_s']);w.writeheader();w.writerow({'validity':'invalid' if self.fail else 'valid','query_input_throughput_tok_s':1})
  return 'failed' if self.fail else 'completed'

class MultiTests(unittest.TestCase):
 def batch(self,t):
  p=pathlib.Path(t)/'batch.json';base={'policy':{'on_benchmark_failure':'continue'},'items':[]}
  for i,c in enumerate(['clear','preserve']):
   base['items'].append({'name':'item'+str(i),'service_config':f'configs/service/spark300b_p{8 if i==0 else 24}.json','cache':c,
    'benchmarks':[{'name':'c12','workload_config':'configs/workload/longdoc_64k_1doc_c12.json'}, {'name':'c24','workload_config':'configs/workload/longdoc_64k_1doc_c24.json'}],
    'output_dir':str(pathlib.Path(t)/('item'+str(i)))})
  p.write_text(json.dumps(base));return p,base
 def test_schema_and_package(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.batch(t);s=compact.prepare(p,pathlib.Path(t)/'state')
   self.assertEqual([i['cache'] for i in s['items']],['clear','preserve'])
   for item in s['items']:
    o=pathlib.Path(item['output_dir']);cfg=json.loads((o/'.internal/package.json').read_text())
    self.assertEqual(len(cfg['benchmarks']),2)
    self.assertTrue((o/'benchmark/01_c12').is_dir());self.assertTrue((o/'benchmark/02_c24').is_dir())
    self.assertNotIn('.internal/benchmark_state.json',cfg['asset_hashes'])
    self.assertNotEqual(cfg['benchmarks'][0]['id'],cfg['benchmarks'][1]['id'])
 def test_bad_schema(self):
  for change in ['duplicate','missing_cache','mix']:
   with tempfile.TemporaryDirectory() as t:
    p,b=self.batch(t)
    if change=='duplicate':b['items'][0]['benchmarks'][1]['name']='c12'
    if change=='missing_cache':del b['items'][0]['cache']
    if change=='mix':b['items'][0]['workload_config']='x'
    p.write_text(json.dumps(b))
    with self.assertRaises(ValueError):compact.references(p)
 def fixture(self,t):
  p,b=self.batch(t);state=compact.prepare(p,pathlib.Path(t)/'state')
  o=pathlib.Path(state['items'][0]['output_dir']);root=o/'.internal'
  # Runtime creates shared directory links; use mock save path adapter for Windows test.
  cfg=json.loads((root/'package.json').read_text());manifest={'files':{'prefill_p0_rank0':{'target':{'host':'localhost','service_ip':'127.0.0.1','port':1}}}}
  return root,cfg,manifest
 def test_sequential_same_services_and_multiple_rows(self):
  with tempfile.TemporaryDirectory() as t:
   root,cfg,m=self.fixture(t);b=Backend()
   import os
   # Simulate runtime path mapping without Windows symlink privilege using a matching directory.
   (root/'benchmark').mkdir()
   for x in cfg['benchmarks']:(root/'benchmark'/x['directory']).mkdir()
   code=multi_benchmark.execute(root,cfg,b,m)
   self.assertEqual(code,0);self.assertEqual(set(b.active),{'prefill_p0_rank0'})
   self.assertEqual([v for k,v in b.calls if k=='bench'],[x['id'] for x in cfg['benchmarks']])
   with (root.parent/'00_all_result.csv').open(encoding='utf-8-sig') as f:self.assertEqual(len(list(csv.DictReader(f))),2)
   with self.assertRaises(ValueError):multi_benchmark.execute(root,cfg,b,m)
 def test_failed_benchmark_continue_but_health_failure_blocks(self):
  for broken in [False,True]:
   with tempfile.TemporaryDirectory() as t:
    root,cfg,m=self.fixture(t);(root/'benchmark').mkdir()
    for x in cfg['benchmarks']:(root/'benchmark'/x['directory']).mkdir()
    b=Backend(fail=True,broken=broken)
    if broken:
     with self.assertRaises(RuntimeError):multi_benchmark.execute(root,cfg,b,m)
     s=json.loads((root/'benchmark_state.json').read_text());self.assertEqual(s['benchmarks'][1]['status'],'not_run')
    else:self.assertEqual(multi_benchmark.execute(root,cfg,b,m),2)
    self.assertEqual(len([x for x in b.calls if x[0]=='bench']),1 if broken else 2)
 def test_item_cache_and_csv_four_rows(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.batch(t);state_dir=pathlib.Path(t)/'state';compact.prepare(p,state_dir);calls=[]
   def run(argv,**kwargs):
    calls.append(argv[-1]);return type('Done',(),{'returncode':0})()
   with patch.object(compact.subprocess,'run',side_effect=run):compact.execute(state_dir)
   self.assertEqual(calls.count('clear'),1)
   with (state_dir/'00_all_result.csv').open(encoding='utf-8-sig') as f:self.assertEqual(len(list(csv.DictReader(f))),4)

if __name__=='__main__':unittest.main(verbosity=2)
