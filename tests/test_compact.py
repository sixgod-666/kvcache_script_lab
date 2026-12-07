import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
R=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from kvcache_lab import compact
BATCH=R/'configs/batches/026_compact_validation.json'

class CompactTests(unittest.TestCase):
 def make(self,t):
  b=json.loads(BATCH.read_text());
  for i,x in enumerate(b['items']):x['output_dir']=str(pathlib.Path(t)/f'item{i}')
  p=pathlib.Path(t)/'batch.json';p.write_text(json.dumps(b));return p,b
 def test_reference_outputs_and_snapshots(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.make(t);state=compact.prepare(p,pathlib.Path(t)/'state')
   for i,item in enumerate(state['items']):
    o=pathlib.Path(item['output_dir'])
    self.assertEqual({p.name for p in o.iterdir()},{'.internal','env','log','benchmark','config.json','start_all.sh','stop_all.sh','benchmark.sh'})
    cli=json.loads((o/'.internal/params/prefill_p0_rank0.json').read_text())
    self.assertEqual(cli['max-running-requests'],['8','24'][i])
    self.assertIn('references',json.loads((o/'config.json').read_text()))
    self.assertNotIn('max-running-requests',json.dumps(b['items'][i]))
    self.assertTrue((o/'.internal/framework/kvcache_lab/distributed.py').exists())
 def test_patch_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.make(t);b['items'][0]['patch']={};p.write_text(json.dumps(b))
   with self.assertRaises(ValueError):compact.references(p)
 def test_overlap_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.make(t);b['items'][1]['output_dir']=b['items'][0]['output_dir']+'/nested';p.write_text(json.dumps(b))
   with self.assertRaises(ValueError):compact.references(p)
 def test_immutable_hashes(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.make(t);state=compact.prepare(p,pathlib.Path(t)/'state')
   o=pathlib.Path(state['items'][0]['output_dir']);settings=json.loads((o/'.internal/package.json').read_text())
   self.assertIn('env/prefill_p0_rank0.sh',settings['asset_hashes'])
   self.assertIn('.internal/framework/kvcache_lab/supervisor.py',settings['asset_hashes'])
 def test_batch_uses_public_scripts(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.make(t);s=pathlib.Path(t)/'state';compact.prepare(p,s);calls=[]
   def run(argv,**kw):
    calls.append(argv[-1]);return type('Result',(),{'returncode':0})()
   with patch.object(compact.subprocess,'run',side_effect=run):state=compact.execute(s)
   self.assertEqual(state['status'],'completed')
   self.assertEqual([pathlib.Path(x).name for x in calls],['clear','start_all.sh','benchmark.sh','stop_all.sh']*2)
 def test_stop_error_blocks_second(self):
  with tempfile.TemporaryDirectory() as t:
   p,b=self.make(t);s=pathlib.Path(t)/'state';compact.prepare(p,s)
   def run(argv,**kw):return type('Result',(),{'returncode':1 if pathlib.Path(argv[-1]).name=='stop_all.sh' else 0})()
   with patch.object(compact.subprocess,'run',side_effect=run):state=compact.execute(s)
   self.assertEqual(state['status'],'blocked');self.assertEqual(state['items'][1]['status'],'prepared')

if __name__=='__main__':unittest.main(verbosity=2)
