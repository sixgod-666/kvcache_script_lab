"""Read-only remote evidence fetch for authorized two-item validation."""
import base64,json,os,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parent
DEST=ROOT/'evidence/025_source_20261206'
if DEST.exists():raise ValueError('Evidence destination already exists')
code='''import pathlib,json,base64
root=pathlib.Path('/mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/log/025_300B_regression_20261205')
out={}
for run in ['20261206_012109_203-long-doc-qa','20261206_033106_203-long-doc-qa']:
 p=root/run
 for f in p.iterdir():
  if f.is_file() and (f.suffix=='.sh' or '.conf_' in f.name):out[run+'/'+f.name]=base64.b64encode(f.read_bytes()).decode()
 log=(p/'test.log').read_text(errors='replace')
 out[run+'/bench_command_evidence.txt']=base64.b64encode(('\\n'.join(x for x in log.splitlines() if 'long_doc_qa.py' in x)).encode()).decode()
print(json.dumps(out))
'''
encoded=base64.b64encode(code.encode()).decode()
env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
cmd='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
r=subprocess.run(['jsc','10.113.129.24',cmd],env=env,capture_output=True,text=True,timeout=120,check=True)
data=json.loads(r.stdout)
DEST.mkdir(parents=True)
for name,value in data.items():
 p=DEST/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(base64.b64decode(value))
print('READ_ONLY_EVIDENCE_FILES',len(data),'AT',DEST)
