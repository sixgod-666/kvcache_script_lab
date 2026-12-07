"""Archive user-selected historical scripts unchanged, remotely and locally; never execute."""
import base64,hashlib,json,os
from pathlib import Path
import subprocess
R=Path(__file__).resolve().parent
REL='models/spark_x2_5_4b/baselines/run_20261128_020507'
SOURCE='/mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/log/015_4B_rollback_matrix_20261127/20261128_020507_203-long-doc-qa'
DEST='/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab/'+REL
code='''from pathlib import Path
import base64,hashlib,json,subprocess
src=Path(SOURCE);dst=Path(DEST)
files=sorted(src.glob('*.sh'))
if len(files)!=12:raise ValueError('Expected reviewed 12 scripts')
if any(p.is_symlink() or not p.is_file() for p in files):raise ValueError('Unexpected source type')
for p in files:subprocess.run(['bash','-n',str(p)],check=True)
dst.mkdir(parents=True,exist_ok=False);(dst/'scripts').mkdir()
manifest={'model':'spark_x2_5_4b','baseline':'run_20261128_020507','source_node':'10.113.129.24','source_run':str(src),'status':'archived_original_not_runtime_adapted','scripts':{},'notes':['Original historical IPs, background nohup, log names and noTHP/NUMA commands retained unchanged','4 independent TP2 P and 4 independent TP2 D replicas, not 4-node distributed groups','Two CPU clients each 180GB; this is not a ready-to-run DFS/L4 baseline','Environment scripts/wrappers/model dependencies not copied or executed']}
output={}
for p in files:
 b=p.read_bytes();target=dst/'scripts'/p.name
 with target.open('xb') as f:f.write(b)
 assert target.read_bytes()==b
 if p.name.startswith('sglang_serve_prefill_'):key='prefill_'+p.name.split('_')[3]
 elif p.name.startswith('sglang_serve_decode_'):key='decode_'+p.name.split('_')[3]
 elif p.name.startswith('mooncake_client_'):key='store_'+p.name.removeprefix('mooncake_client_').removesuffix('.sh').replace('.','_')
 elif p.name=='mooncake_master.sh':key='master'
 else:key='router'
 manifest['scripts'][key]={'path':'scripts/'+p.name,'sha256':hashlib.sha256(b).hexdigest(),'size':len(b)}
 output['scripts/'+p.name]=base64.b64encode(b).decode()
b=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\\n').encode()
(dst/'manifest.json').write_bytes(b);output['manifest.json']=base64.b64encode(b).decode()
print(json.dumps(output))
'''

def main():
 target=R/REL
 if target.exists():raise ValueError('Local baseline exists, do not overwrite')
 script='SOURCE='+repr(SOURCE)+'\nDEST='+repr(DEST)+'\n'+code
 encoded=base64.b64encode(script.encode()).decode()
 env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
 cmd='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
 result=subprocess.run(['jsc','10.113.129.24',cmd],env=env,capture_output=True,text=True,encoding='utf-8',timeout=120)
 if result.returncode:raise RuntimeError('Remote import failed/unknown; no automatic replay: '+result.stdout+result.stderr)
 files=json.loads(result.stdout);target.mkdir(parents=True)
 for name,value in files.items():
  p=target/name;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(base64.b64decode(value))
 manifest=json.loads((target/'manifest.json').read_text(encoding='utf-8'))
 for entry in manifest['scripts'].values():assert hashlib.sha256((target/entry['path']).read_bytes()).hexdigest()==entry['sha256']
 print(json.dumps({'local':str(target),'remote':DEST,'scripts':len(manifest['scripts']),'sha256_all_match':True,'syntax':'12 bash -n passed','status':manifest['status']},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
