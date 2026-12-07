"""Explicit new-directory deployment of approved validation source; no service execution."""
import base64,hashlib,json,os,pathlib,subprocess,zlib
R=pathlib.Path(__file__).resolve().parent
TARGET='/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab'
selected=[]
for prefix in ['src','models/spark_300b/baselines/025_reference_20261206']:
 selected += [p for p in (R/prefix).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
selected += [R/'overlays/l4/025_reference_profile.json',R/'configs/025_two_item_validation.json']
files={p.relative_to(R).as_posix():base64.b64encode(p.read_bytes()).decode() for p in selected}
payload=base64.b64encode(zlib.compress(json.dumps(files).encode(),9)).decode()
if len(payload)>29000:raise ValueError('Transfer size requires reviewed chunked method; no automatic fallback')
code='''import pathlib,json,base64,zlib,hashlib
root=pathlib.Path(TARGET)
root.mkdir(exist_ok=False)
files=json.loads(zlib.decompress(base64.b64decode(PAYLOAD)))
manifest={}
for name,encoded in files.items():
 relative=pathlib.PurePosixPath(name)
 if relative.is_absolute() or '..' in relative.parts:raise ValueError(name)
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
 b=base64.b64decode(encoded);p.write_bytes(b);assert p.read_bytes()==b
 manifest[name]=hashlib.sha256(b).hexdigest()
(root/'deployment_manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({'directory':str(root),'files':len(files),'hashes':manifest}))
'''
code='TARGET='+repr(TARGET)+'\nPAYLOAD='+repr(payload)+'\n'+code
encoded=base64.b64encode(code.encode()).decode()
env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
cmd='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
r=subprocess.run(['jsc','10.113.129.24',cmd],env=env,capture_output=True,text=True,timeout=120)
print(r.stdout);print(r.stderr)
if r.returncode:raise SystemExit(r.returncode)
(R/'evidence/deployment_20261207.json').write_text(r.stdout,encoding='utf-8')
