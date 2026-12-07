import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.batch import expand,execute,save

class Backend:
 def __init__(self,fail=False,stop_fail=False):self.events=[];self.active=False;self.n=0;self.fail=fail;self.stop_fail=stop_fail
 def preflight(self,s,o):self.events.append('preflight')
 def clear_cache(self,p):
  if self.active:raise RuntimeError('active during clear')
  self.events.append('clear')
 def start(self,p):
  if self.active:raise RuntimeError('overlapping services')
  self.active=True;self.n+=1;self.events.append('start'+str(self.n));return {'pid':self.n}
 def bench(self,p):self.events.append('bench');return 'failed' if self.fail and self.n==1 else 'completed'
 def stop(self,p,owned):
  self.events.append('stop')
  if self.stop_fail:raise RuntimeError('ownership mismatch')
  self.active=False
 def verify_stopped(self,p):
  if self.active:raise RuntimeError('active')
  self.events.append('verified')

class BatchTests(unittest.TestCase):
 def state(self,n,cache):return {'status':'prepared','policy':{'cache':cache},'items':[{'name':str(i),'directory':str(i),'status':'pending'} for i in range(n)]}
 def run_batch(self,n,cache,backend):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)
   for i in range(n):(p/str(i)).mkdir()
   save(p,self.state(n,cache));return execute(p,backend)
 def test_eight_restart_barriers(self):
  b=Backend();s=self.run_batch(8,'clear',b)
  self.assertEqual(s['status'],'completed');self.assertEqual(b.events.count('clear'),8)
  for i in range(1,8):self.assertLess(b.events.index('start'+str(i)),b.events.index('start'+str(i+1)))
  self.assertFalse(b.active)
 def test_preserve_no_delete(self):
  b=Backend();self.run_batch(2,'preserve',b);self.assertNotIn('clear',b.events)
 def test_failure_continue(self):
  b=Backend(fail=True);s=self.run_batch(2,'clear',b)
  self.assertEqual([i['status'] for i in s['items']],['failed','completed'])
 def test_stop_failure_blocks(self):
  b=Backend(stop_fail=True);s=self.run_batch(2,'clear',b)
  self.assertEqual(s['status'],'blocked');self.assertEqual(b.n,1);self.assertEqual(s['items'][1]['status'],'pending')
 def test_independent_patch(self):
  c={'base':{'x':{'n':1}},'policy':{'cache':'clear'},'items':[{'name':'a','patch':{'x':{'n':2}}},{'name':'b'}]}
  values,p=expand(c);self.assertEqual(values[0][1]['x']['n'],2);self.assertEqual(values[1][1]['x']['n'],1)
  self.assertEqual(c['base']['x']['n'],1)
 def test_unsafe_selector(self):
  with self.assertRaises(ValueError):expand({'base':{},'policy':{'cache':'clear'},'items':[{'name':'../x'}]})

if __name__=='__main__':unittest.main(verbosity=2)
