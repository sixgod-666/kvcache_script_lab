"""Explicit reviewed per-file update for compact-package validation; no services started."""
import base64,hashlib,json,os
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parent
REMOTE='/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab'
FILES=['src/kvcache_lab/compact.py','src/kvcache_lab/package_entry.py','src/kvcache_lab/cli.py',
 'configs/service/spark300b_p8.json','configs/service/spark300b_p24.json',
 'configs/workload/longdoc_64k_1doc_c12.json','configs/workload/longdoc_64k_1doc_c24.json',
 'configs/batches/026_compact_validation.json']
OLD_CLI='b9b7500f105a9fe8dc74af54d066d813f91ae0dc52a9b9eda6bea57d1859d7bb'

def main():
 env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
 for name in FILES:
  b=(R/name).read_bytes();expected=hashlib.sha256(b).hexdigest()
  code='from pathlib import Path\nimport hashlib,base64\np=Path('+repr(REMOTE+'/'+name)+')\n'
  if name.endswith('/cli.py'):
   code+='assert hashlib.sha256(p.read_bytes()).hexdigest()=='+repr(OLD_CLI)+'\nbackup=p.with_suffix(".py.before_compact");backup.open("xb").write(p.read_bytes())\n'
  else:code+='assert not p.exists(), "Refuse overwrite"\n'
  code+='p.parent.mkdir(parents=True,exist_ok=True)\nb=base64.b64decode('+repr(base64.b64encode(b).decode())+')\n'
  code+='p.write_bytes(b)\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='+repr(expected)+'\nprint('+repr(name)+'+" HASH_MATCH")'
  encoded=base64.b64encode(code.encode()).decode()
  if len(encoded)>29000:raise ValueError('File too large')
  command='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
  r=subprocess.run(['jsc','10.113.129.24',command],env=env,capture_output=True,text=True,timeout=120)
  print(r.stdout,flush=True)
  if r.returncode:raise RuntimeError('Unknown/failed transfer, do not retry automatically: '+r.stderr+r.stdout)

if __name__=='__main__':main()
