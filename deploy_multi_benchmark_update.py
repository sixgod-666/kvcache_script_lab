"""Explicit reviewed per-file update; no service start, stop or DFS action."""
import base64,hashlib,os
from pathlib import Path
import subprocess,zlib
R=Path(__file__).resolve().parent;REMOTE='/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab'
OLD={'compact.py':'093d5a56743cfc9e99489fadbd787d091461f2babacc0a985d474e3dc79cf21d',
'package_entry.py':'6351f3f840fdfc618a8c1f09a9aa33defe364e43a00fad8825d9de085cb2c1e4',
'distributed.py':'4889f3085193d0c5d124d8edbcbf348b8491b09304be7d7e0f417943eb3c19c5',
'results/long_doc.py':'e84018f5e09d955812347d43917106fe80d8409e09e1b92924ab673502ac228e'}

def main():
 env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
 files=['src/kvcache_lab/'+x for x in OLD]+['src/kvcache_lab/multi_benchmark.py','configs/batches/026_multi_benchmark_validation.json']
 for name in files:
  b=(R/name).read_bytes();relative=name.removeprefix('src/kvcache_lab/');payload=base64.b64encode(zlib.compress(b)).decode()
  code='from pathlib import Path\nimport base64,zlib,hashlib\np=Path('+repr(REMOTE+'/'+name)+')\n'
  if relative in OLD:
   code+='assert hashlib.sha256(p.read_bytes()).hexdigest()=='+repr(OLD[relative])+'\nbackup=p.with_suffix(".py.before_multi_benchmark");backup.open("xb").write(p.read_bytes())\n'
  else:code+='assert not p.exists(), "Refuse overwrite"\n'
  code+='p.parent.mkdir(parents=True,exist_ok=True)\nb=zlib.decompress(base64.b64decode('+repr(payload)+'))\np.write_bytes(b)\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='+repr(hashlib.sha256(b).hexdigest())+'\nprint('+repr(name)+'+" HASH_MATCH")'
  encoded=base64.b64encode(code.encode()).decode()
  if len(encoded)>29000:raise ValueError('File transfer too large')
  cmd='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
  r=subprocess.run(['jsc','10.113.129.24',cmd],env=env,text=True,capture_output=True,timeout=120)
  print(r.stdout,flush=True)
  if r.returncode:raise RuntimeError('Write status failed/unknown; stop, do not replay: '+r.stdout+r.stderr)

if __name__=='__main__':main()
