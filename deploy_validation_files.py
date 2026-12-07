"""User-approved per-file deployment. No overwrites, no service/cache operations."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zlib
R=Path(__file__).resolve().parent
TARGET='/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab'

def main():
    selected=[]
    for prefix in ['src','models/spark_300b/baselines/025_reference_20261206']:
        selected.extend(p for p in (R/prefix).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    selected.extend([R/'overlays/l4/025_reference_profile.json',R/'configs/025_two_item_validation.json'])
    manifest={p.relative_to(R).as_posix():{'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in selected}
    env=os.environ.copy();env.update(JSC_ACCOUNT='yb',JSC_ACCOUNT_USER='sugon_storage')
    def call(code):
        encoded=base64.b64encode(code.encode()).decode()
        if len(encoded)>29000:raise ValueError('Single file exceeds reviewed command limit')
        cmd='python3 -I -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
        result=subprocess.run(['jsc','10.113.129.24',cmd],env=env,capture_output=True,text=True,encoding='utf-8',timeout=120)
        if result.returncode:raise RuntimeError('Stopped; remote outcome may be unknown, do not automatically retry: '+result.stdout+result.stderr)
        return result.stdout
    # Check size of every future call payload before creating the target.
    codes=[]
    for p in selected:
        name=p.relative_to(R).as_posix();b=p.read_bytes()
        data=base64.b64encode(zlib.compress(b)).decode()
        code='import pathlib,base64,zlib,hashlib,json\nroot=pathlib.Path('+repr(TARGET)+')\np=root/'+repr(name)+'\n'
        code+='assert not p.exists(), "Refuse existing target"\np.parent.mkdir(parents=True,exist_ok=True)\n'
        code+='b=zlib.decompress(base64.b64decode('+repr(data)+'))\n'
        code+='with p.open("xb") as f:f.write(b)\n'
        code+='assert hashlib.sha256(p.read_bytes()).hexdigest()=='+repr(manifest[name]['sha256'])+'\n'
        code+='print(json.dumps({"file":'+repr(name)+',"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}))'
        if len(base64.b64encode(code.encode()))>29000:raise ValueError('File too large: '+name)
        codes.append((name,code))
    print('FILES',len(codes),'BYTES',sum(x['size'] for x in manifest.values()),flush=True)
    call('from pathlib import Path\np=Path('+repr(TARGET)+')\nassert p.parent.is_dir()\np.mkdir(exist_ok=False)\nprint("NEW_DIRECTORY_CREATED")')
    for name,code in codes:
        call(code);print('HASH_MATCH',name,flush=True)
    code='from pathlib import Path\nimport hashlib,json\nr=Path('+repr(TARGET)+')\nexpected='+repr(manifest)+'\n'
    code+='actual={p.relative_to(r).as_posix():{"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in r.rglob("*") if p.is_file()}\nassert actual==expected\n'
    code+='with (r/"deployment_manifest.json").open("x") as f:json.dump(actual,f,indent=2)\nprint(json.dumps({"files":len(actual),"all_match":True,"target":str(r)}))'
    report=call(code)
    destination=R/'evidence/deployment_per_file_20261207.json'
    with destination.open('x',encoding='utf-8') as f:f.write(report)
    print(report,flush=True)

if __name__=='__main__':main()
