"""Explicit one-shot sync to a NEW remote directory; no service execution."""
import base64
import hashlib
import json
import os
import pathlib
import subprocess
import zlib
ROOT = pathlib.Path(__file__).resolve().parent
TARGET = '/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab'

def main():
    files = {p.relative_to(ROOT).as_posix(): base64.b64encode(p.read_bytes()).decode()
             for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts
             and p.name not in ('sync_preview.py', 'validation.json')}
    payload = base64.b64encode(zlib.compress(json.dumps(files).encode(), 9)).decode()
    if len(payload) > 26000:
        raise ValueError('Payload exceeds reviewed argv transfer size')
    code = '''import pathlib,json,base64,zlib,hashlib,subprocess
root=pathlib.Path(TARGET)
root.mkdir(exist_ok=False)
files=json.loads(zlib.decompress(base64.b64decode(PAYLOAD)))
for name,encoded in files.items():
 p=root/name
 if pathlib.PurePosixPath(name).is_absolute() or '..' in pathlib.PurePosixPath(name).parts: raise ValueError(name)
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(base64.b64decode(encoded))
 assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256(base64.b64decode(encoded)).digest()
checks=[]
for p in sorted((root/'output/300b_preview').glob('*.sh')):
 r=subprocess.run(['bash','-n',str(p)],capture_output=True,text=True)
 checks.append({'file':p.name,'returncode':r.returncode,'stderr':r.stderr})
r=subprocess.run(['python3','-I',str(root/'tests/test_generate.py')],capture_output=True,text=True)
report={'remote_root':str(root),'transferred_files':len(files),'sha256_all_match':True,'shell_checks':checks,'unittest_returncode':r.returncode,'unittest_output':r.stderr,'services_started':False}
(root/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
if r.returncode or any(c['returncode'] for c in checks): raise SystemExit(1)
'''
    code='TARGET='+repr(TARGET)+'\nPAYLOAD='+repr(payload)+'\n'+code
    # Plain code is encoded once; only reviewed local files are transmitted.
    encoded=base64.b64encode(code.encode()).decode()
    env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
    command='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    r=subprocess.run(['jsc','10.113.129.24',command],env=env,capture_output=True,text=True,encoding='utf-8',timeout=240)
    if r.returncode:
        print(r.stdout);print(r.stderr);raise SystemExit(r.returncode)
    report=json.loads(r.stdout)
    (ROOT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
