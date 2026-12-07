import copy
import json
import pathlib
import sys
import tempfile
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.overrides import validate,effective,apply
from kvcache_lab.catalog import load_experiment
from kvcache_lab.generation import generate
BASE=ROOT/'experiments/examples/spark300b_multi_pd.json'
EXAMPLE=ROOT/'experiments/examples/spark300b_multi_pd_overrides.json'

class OverrideTests(unittest.TestCase):
 def setUp(self):self.exp,self.d,*_=load_experiment(BASE)
 def test_scope_isolation(self):
  with tempfile.TemporaryDirectory() as t:
   a=pathlib.Path(t)/'a';b=pathlib.Path(t)/'b'
   generate(BASE,a);r=generate(EXAMPLE,b)
   changed={p.name for p in (a/'scripts').iterdir() if p.read_bytes()!=(b/'scripts'/p.name).read_bytes()}
   self.assertEqual(changed,{'prefill_p1_rank0.sh','decode_d0_rank1.sh'})
   text=(b/'scripts/prefill_p1_rank0.sh').read_text(encoding='utf-8')
   self.assertIn('--max-running-requests=8',text)
   self.assertIn('export MOONCAKE_DFS_BATCH_READ_THREADS=16',text)
   self.assertIn('decode_d0_rank1',r['effective_overrides'])
 def test_priority(self):
  o={'roles':{'prefill':{'env':{'X':'role'}}},'groups':{'p1':{'env':{'X':'group'}}},'instances':{'prefill_p1_rank0':{'env':{'X':'member'}}}}
  validate(o,self.d['groups'])
  self.assertEqual(effective(o,'prefill','p1','prefill_p1_rank0')[0]['env']['X'],'member')
 def test_cli_types_and_literals(self):
  s='export X=old\nSERVER_ARGS=(\n  --flag\n  --list 1 2\n  --value 3\n)\n'
  r=apply(s,{'env':{'X':'$(touch forbidden); a b','NEW':'yes'},'cli':{'flag':None,'list':['4','8'],'value':'9','new':True}})
  self.assertNotIn('--flag',r);self.assertIn('--list=4 8',r);self.assertIn('--new\n',r)
  self.assertIn("export X='$(touch forbidden); a b'",r)
 def test_invalid_and_protected(self):
  for o in [{'groups':{'typo':{'env':{'X':'1'}}}}, {'roles':{'prefill':{'cli':{'tp-size':'4'}}}},
            {'roles':{'decode':{'env':{'LOCAL_IP':'1'}}}}, {'groups':{'p0':{'cli':{'x':False}}}},
            {'groups':{'p0':{'env':{'X':'bad\nline'}}}}]:
   with self.assertRaises(ValueError):validate(o,self.d['groups'])
 def test_ambiguous(self):
  for s,b in [('SERVER_ARGS=(\n --x 1\n --x 2\n)\n',{'env':{},'cli':{'x':'3'}}),
              ('unset X\nSERVER_ARGS=(\n)\n',{'env':{'X':'1'},'cli':{}}),
              ('SERVER_ARGS=(\n --x 1 --y 2\n)\n',{'env':{},'cli':{'x':'3'}})]:
   with self.assertRaises(ValueError):apply(s,b)
 def test_fail_before_output(self):
  with tempfile.TemporaryDirectory() as t:
   exp=copy.deepcopy(self.exp);exp['overrides']={'groups':{'missing':{'env':{'X':'1'}}}}
   p=pathlib.Path(t)/'input.json';p.write_text(json.dumps(exp),encoding='utf-8');out=pathlib.Path(t)/'output'
   with self.assertRaises(ValueError):generate(p,out)
   self.assertFalse(out.exists())
 def test_no_override_byte_compatible(self):
  with tempfile.TemporaryDirectory() as t:
   out=pathlib.Path(t)/'new';generate(BASE,out)
   old=ROOT/'log/demo_multi_pd_v1/scripts'
   self.assertTrue((out/'log').is_dir())
   self.assertFalse((out/'services').exists())
   for p in (out/'scripts').iterdir():
    expected=(old/p.name).read_bytes().replace(b'../services/', b'../log/')
    self.assertEqual(p.read_bytes(),expected)

if __name__=='__main__':unittest.main(verbosity=2)
