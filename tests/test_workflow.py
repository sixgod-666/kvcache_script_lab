"""Only synthetic CPU fixtures; never starts model services or Docker."""
import copy
import csv
import hashlib
import json
import pathlib
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.configuration import normalize
from kvcache_lab.catalog import read_json,load_experiment
from kvcache_lab.workflow import execute,prepare
from kvcache_lab.execution.transport import Process,command
from kvcache_lab.execution.readiness import wait
from kvcache_lab.results.long_doc import summarize
from kvcache_lab.benchmarking.long_doc import build

SUMMARY={'query_ttft_per_prompt':1.2,'query_input_throughput':100.0,'warmup_input_throughput':20.0,
 'failed_requests':0,'pre_warmup_failed_requests':0,'query_success_empty_requests':0,'warmup_success_empty_requests':0,
 'query_requests':2,'warmup_requests':2,'query_failed_requests':0,'warmup_failed_requests':0,
 'query_success_text_requests':2,'warmup_success_text_requests':2,'query_actual_cache_hit':None,
 'cache_report':'not_detected','fixture_only':True}

class WorkflowTests(unittest.TestCase):
 def config(self):return read_json(ROOT/'configs/examples/spark300b_long_doc.json')
 def test_container_inheritance(self):
  c=self.config();c['deployment']['groups'][1]['container']='other'
  c['deployment']['groups'][1]['members'][0]['container']=None
  c['deployment']['store']['container']=None
  n=normalize(c)
  self.assertEqual(n['deployment']['groups'][0]['members'][0]['container'],'300b_1203_yb')
  self.assertIsNone(n['deployment']['groups'][1]['members'][0]['container'])
  self.assertIsNone(n['deployment']['store']['container'])
  self.assertNotIn('container',c['deployment']['groups'][0]['members'][0])
  c['deployment']['default_container']=''
  with self.assertRaises(ValueError):normalize(c)
 def test_inline_overrides_and_snapshot(self):
  c=self.config()
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'config.json';p.write_text(json.dumps(c),encoding='utf-8');o=pathlib.Path(t)/'out'
   plan=prepare(p,o)
   self.assertEqual(read_json(o/'inputs/config.json'),c)
   self.assertEqual(len(plan['services']),7)
   self.assertTrue((o/'scripts/benchmark.sh').exists())
   self.assertFalse((o/'00_all_result.csv').exists())
   self.assertIn('--max-running-requests=12',(o/'scripts/prefill_p1_rank0.sh').read_text(encoding='utf-8'))
 def test_command_mapping_and_rejection(self):
  with tempfile.TemporaryDirectory() as t:
   out=pathlib.Path(t)
   with patch('kvcache_lab.execution.transport.sys.platform','linux'):
    args,cwd=command(['bash',str(out/'scripts/a.sh')],{'host':'localhost','container':'box','output_mount':'/out'},out/'benchmark',out)
    self.assertEqual(args[:5],['docker','exec','-w','/out/benchmark','box'])
    self.assertEqual(args[-1],'/out/scripts/a.sh')
    with self.assertRaises(ValueError):command(['x'],{'host':'localhost','container':'box'},out,out)
   with self.assertRaises(ValueError):command(['x'],{'host':'192.0.2.200'},out,out)
 def fixture(self,t):
  out=pathlib.Path(t);(out/'benchmark').mkdir();(out/'log').mkdir()
  (out/'models').write_text('{}',encoding='utf-8')
  tool=out/'fixture_benchmark.py'
  tool.write_text('import json,csv\nwith open("warmup_round.csv","w",newline="") as f:\n w=csv.writer(f);w.writerow(["status","ttft"]);w.writerow(["success_text",2]);w.writerow(["success_text",4])\nprint('+repr(json.dumps(SUMMARY))+')\n',encoding='utf-8')
  s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close()
  e={'host':'localhost','container':None,'python':sys.executable,'tool_path':str(tool),'tool_sha256':hashlib.sha256(tool.read_bytes()).hexdigest()}
  plan={'services':[{'id':'fixture_http','phase':'master','execution':{'host':'localhost','container':None},
        'argv':[sys.executable,'-I','-m','http.server',str(port),'--bind','127.0.0.1'],
        'probes':[{'type':'tcp','host':'127.0.0.1','port':port}]}],
       'benchmark':{'argv':[sys.executable,'-I',str(tool)],'execution':e,'timeout_seconds':3,
                    'base_url':f'http://127.0.0.1:{port}'},
       'lifecycle':{'cleanup_owned':True,'readiness_timeout_seconds':3}}
  return out,plan
 def test_actual_local_fixture_run(self):
  with tempfile.TemporaryDirectory() as t:
   o,p=self.fixture(t);state=execute(p,o,'run')
   self.assertEqual(state['status'],'completed')
   with (o/'00_all_result.csv').open(encoding='utf-8-sig') as f:row=next(csv.DictReader(f))
   self.assertEqual(row['warmup_ttft_s'],'3.0');self.assertEqual(row['raw_fixture_only'],'True')
   self.assertEqual(state['services'],'owned local processes stopped')
 def test_bench_reuses_fixture_service(self):
  with tempfile.TemporaryDirectory() as t:
   o,p=self.fixture(t);s=p['services'][0]
   process=Process(s['argv'],str(o),o/'fixture_http.log')
   try:
    wait({'http':process},s['probes'],3)
    state=execute(p,o,'bench');self.assertEqual(state['status'],'completed')
    self.assertIsNone(process.poll())
   finally:process.stop()
 def test_start_failure_does_not_benchmark(self):
  with tempfile.TemporaryDirectory() as t:
   o,p=self.fixture(t);p['services'][0]['argv']=['no_such_executable_lab']
   with self.assertRaises(OSError):execute(p,o,'run')
   self.assertFalse((o/'benchmark/stdout.log').exists())
   self.assertEqual(read_json(o/'execution.json')['status'],'failed')
 def test_remote_and_container_execution_fail_closed(self):
  for remote in [True,False]:
   with tempfile.TemporaryDirectory() as t:
    o,p=self.fixture(t)
    if remote:p['benchmark']['execution']['host']='192.0.2.1'
    else:p['benchmark']['execution']['container']='box'
    with self.assertRaises(ValueError):execute(p,o,'run')
    self.assertFalse((o/'benchmark/stdout.log').exists())
 def test_timeout_and_nonzero(self):
  for argv,seconds in [([sys.executable,'-I','-c','import time;time.sleep(10)'],0.05),([sys.executable,'-I','-c','raise SystemExit(2)'],3)]:
   with tempfile.TemporaryDirectory() as t:
    o,p=self.fixture(t);p['benchmark']['argv']=argv;p['benchmark']['timeout_seconds']=seconds
    state=execute(p,o,'run');self.assertEqual(state['status'],'invalid')
 def test_bad_results(self):
  for text in ['',json.dumps(SUMMARY)+'\n'+json.dumps(SUMMARY),json.dumps(dict(SUMMARY,query_success_empty_requests=1))]:
   with tempfile.TemporaryDirectory() as t:
    o=pathlib.Path(t);(o/'benchmark').mkdir();(o/'benchmark/stdout.log').write_text(text,encoding='utf-8')
    self.assertEqual(summarize(o,{'returncode':0,'timed_out':False})['validity'],'invalid')
 def test_readiness_exit_and_timeout(self):
  class Dead:
   def poll(self):return 1
  with self.assertRaises(RuntimeError):wait({'dead':Dead()},[],1)
  with patch('kvcache_lab.execution.readiness.check',return_value=False):
   with self.assertRaises(TimeoutError):wait({},[{'type':'http','url':'http://localhost'}],0.01,0.01)
 def test_port_collision_prevents_start(self):
  with tempfile.TemporaryDirectory() as t:
   o,p=self.fixture(t);probe=p['services'][0]['probes'][0]
   sock=socket.socket();sock.bind((probe['host'],probe['port']));sock.listen()
   try:
    with self.assertRaises(OSError):execute(p,o,'run')
    self.assertFalse((o/'benchmark/stdout.log').exists())
   finally:sock.close()
 def test_http_non200_is_not_ready(self):
  from kvcache_lab.execution.readiness import check
  with tempfile.TemporaryDirectory() as t:
   o,p=self.fixture(t);s=p['services'][0]
   process=Process(s['argv'],str(o),o/'fixture_http.log')
   try:
    wait({'http':process},s['probes'],3)
    self.assertFalse(check({'type':'http','url':p['benchmark']['base_url']+'/missing'}))
   finally:process.stop()
 def test_unknown_input_and_missing_mapping(self):
  c=self.config();c['unknown']=1
  with self.assertRaises(ValueError):normalize(c)
  c=self.config();del c['test']['execution']['output_mount']
  with self.assertRaises(ValueError):build(c['test'],c['deployment'])
 def test_invalid_workload(self):
  c=self.config()
  for key,value in [('num_documents',0),('repeat_mode','bad'),('unknown',1)]:
   test=copy.deepcopy(c['test']);test['parameters'][key]=value
   with self.assertRaises(ValueError):build(test,c['deployment'])

if __name__=='__main__':unittest.main(verbosity=2)
