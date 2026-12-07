import copy
import json
import pathlib
import sys
import tempfile
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.deployment import validate,render
from kvcache_lab.catalog import load_experiment
from kvcache_lab.generation import generate
EXP=ROOT/'experiments/examples/spark300b_multi_pd.json'

class DeploymentTests(unittest.TestCase):
 def setUp(self):self.exp,self.d,self.overlay,self.scripts,self.meta=load_experiment(EXP)
 def test_multi_p_generation(self):
  with tempfile.TemporaryDirectory(prefix='space test ') as tmp:
   out=pathlib.Path(tmp)/'custom logs'
   r=generate(EXP,out)
   self.assertEqual(len(r['files']),7)
   self.assertIn('prefill_p1_rank0',r['files'])
   text=(out/'scripts/router_0.sh').read_text(encoding='utf-8')
   self.assertEqual(text.count('  --prefill '),2);self.assertEqual(text.count('  --decode '),1)
   p=(out/'scripts/prefill_p1_rank0.sh').read_text(encoding='utf-8')
   self.assertIn('export LOCAL_IP=192.0.2.21',p)
   self.assertIn('export HIP_VISIBLE_DEVICES=0,1,2,3,4,5,6,7',p)
   with self.assertRaises(ValueError):generate(EXP,out)
 def test_collisions(self):
  for kind in ['devices','port','rank','cards','ip']:
   d=copy.deepcopy(self.d);m=d['groups'][1]['members'][0]
   if kind in ['devices','port']:m['host']=d['groups'][0]['members'][0]['host']
   if kind=='devices':m['port']=30200;m['bootstrap_port']=9000;d['groups'][1]['dist_port']=5120
   if kind=='rank':m['rank']=1
   if kind=='cards':m['device_ids']=[0]
   if kind=='ip':m['service_ip']='not-an-ip'
   with self.assertRaises(ValueError,msg=kind):validate(d)
 def test_multiple_d_and_four_node(self):
  d=copy.deepcopy(self.d);g=copy.deepcopy(d['groups'][-1]);g['id']='d1'
  for i,m in enumerate(g['members']):m['host']=m['service_ip']='192.0.2.'+str(40+i)
  d['groups'].append(g);validate(d)
  g=d['groups'][-1];g['baseline_script']='decode_4node'
  for i in [2,3]:
   m=copy.deepcopy(g['members'][0]);m.update(rank=i,host='192.0.2.'+str(40+i),service_ip='192.0.2.'+str(40+i));g['members'].append(m)
  validate(d)
  from kvcache_lab.catalog import read_json,resolve
  meta=read_json(resolve(ROOT,d['baseline_manifest']))
  original=resolve(resolve(ROOT,d['baseline_manifest']).parent,meta['scripts']['decode_4node']['path']).read_text(encoding='utf-8')
  text=render(original,'decode','decode_d1_rank3',d,g,g['members'][3])
  self.assertIn('export NNODES=4',text);self.assertIn('export LOCAL_IP=192.0.2.43',text)
 def test_deterministic(self):
  with tempfile.TemporaryDirectory() as tmp:
   a=pathlib.Path(tmp)/'a';b=pathlib.Path(tmp)/'b'
   generate(EXP,a);generate(EXP,b)
   self.assertEqual({p.relative_to(a):p.read_bytes() for p in a.rglob('*') if p.is_file()},
                    {p.relative_to(b):p.read_bytes() for p in b.rglob('*') if p.is_file()})

if __name__=='__main__':unittest.main(verbosity=2)
