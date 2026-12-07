import json
import pathlib
import sys
import tempfile
import unittest
import subprocess
import shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.env_package import generate,template
from kvcache_lab.argv_patch import patch
from kvcache_lab.catalog import load_experiment
CONFIG=ROOT/'configs/examples/spark300b_long_doc.json'

class PackageTests(unittest.TestCase):
 def test_patch_tokens(self):
  self.assertEqual(patch(['--x','1','--list','1','2','--remove'],{'x':'space value','list':['-1','8'],'remove':None,'flag':True}),['--x=space value','--list=-1','8','--flag'])
  self.assertEqual(patch(['--x=old'],{'x':''}),['--x='])
  with self.assertRaises(ValueError):patch(['--x','1','--x=2'],{'x':'3'})
 def test_package_and_baseline(self):
  with tempfile.TemporaryDirectory() as t:
   out=pathlib.Path(t)/'pkg';m=generate(CONFIG,out)
   _,d,_,scripts,_=load_experiment(CONFIG)
   for name,(_,text) in scripts.items():self.assertEqual((out/'baseline'/f'{name}.sh').read_bytes(),text.encode())
   a=(out/'scripts/prefill_p0_rank0.sh').read_text();b=(out/'scripts/prefill_p1_rank0.sh').read_text()
   self.assertIn('templates/prefill.sh',a);self.assertIn('templates/prefill.sh',b)
   templ=(out/'templates/prefill.sh').read_text(encoding='utf-8')
   self.assertNotIn('192.0.2.20',templ)
   self.assertEqual(json.loads((out/'params/prefill_p1_rank0.json').read_text())['max-running-requests'],'12')
   with self.assertRaises(ValueError):generate(CONFIG,out)
 def test_eight_independent_packages(self):
  original=json.loads(CONFIG.read_text(encoding='utf-8'))
  with tempfile.TemporaryDirectory() as t:
   for i in range(8):
    c=json.loads(json.dumps(original));c['deployment']['groups'][0]['overrides']['cli']['max-running-requests']=str(i+1)
    p=pathlib.Path(t)/f'input{i}.json';p.write_text(json.dumps(c),encoding='utf-8');out=pathlib.Path(t)/f'output{i}'
    generate(p,out)
   for i in range(8):
    value=json.loads((pathlib.Path(t)/f'output{i}/params/prefill_p0_rank0.json').read_text())
    self.assertEqual(value['max-running-requests'],str(i+1))
 def test_hook_failure_and_literal_env(self):
  if not shutil.which('bash'):self.skipTest('bash unavailable')
  # Synthetic shell, never a real service. Replace final exec with a capture builtin.
  original='''#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
export X=fixed
SERVER_ARGS=(
 --x 1
)
exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"
'''
  s=template(original,'prefill').replace('exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"','printf "%s\\n" "$X" "${SERVER_ARGS[@]}"')
  with tempfile.TemporaryDirectory() as t:
   out=pathlib.Path(t);(out/'runtime').mkdir()
   (out/'runtime/argv_patch.py').write_bytes((ROOT/'src/kvcache_lab/argv_patch.py').read_bytes())
   (out/'env.sh').write_text("export X='$(touch SHOULD_NOT_EXIST)'\n",encoding='utf-8')
   (out/'params.json').write_text('{"x":"space value"}',encoding='utf-8')
   # Test host has python but not python3; production template retains python3.
   s=s.replace('if ! python3 -I ', 'if ! '+__import__('shlex').quote(sys.executable.replace('\\\\','/'))+' -I ')
   (out/'run.sh').write_text(s,encoding='utf-8')
   # Use POSIX conversion via cd/pwd; avoid Windows path interpretation inside Bash.
   drive=str(out).replace('\\','/')
   cmd='cd "'+drive+'"; export KVCACHE_PACKAGE_ROOT="$PWD" KVCACHE_INSTANCE_ENV="$PWD/env.sh" KVCACHE_INSTANCE_PARAMS="$PWD/params.json"; bash run.sh'
   r=subprocess.run(['bash','-c',cmd],capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stderr);self.assertIn('$(touch SHOULD_NOT_EXIST)',r.stdout);self.assertIn('--x=space value',r.stdout)
   self.assertFalse((out/'SHOULD_NOT_EXIST').exists())
   (out/'params.json').write_text('INVALID',encoding='utf-8')
   r=subprocess.run(['bash','-c',cmd],capture_output=True,text=True)
   self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,'')

if __name__=='__main__':unittest.main(verbosity=2)
