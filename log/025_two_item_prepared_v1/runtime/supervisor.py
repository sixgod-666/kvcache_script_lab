"""Linux per-package ownership supervisor. Run inside the target container."""
import argparse
import json
import os
from pathlib import Path
import signal
import shlex
import subprocess
import time
import uuid

def identity(pid):
    text=Path(f'/proc/{pid}/stat').read_text();rest=text[text.rindex(')')+2:].split()
    return {'pid':pid,'pgid':int(rest[2]),'starttime':rest[19],'state':rest[0]}

def members(pgid):
    found=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            x=identity(int(p.name))
            if x['pgid']==pgid and x['state']!='Z':found.append(x['pid'])
        except (OSError,ValueError):pass
    return found

def record(path,data):
    p=Path(path);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(data),encoding='utf-8');tmp.replace(p)

def start(path,script,log):
    p=Path(path)
    if p.exists():raise ValueError('Ownership file already exists; no implicit restart')
    token=uuid.uuid4().hex;env=os.environ.copy();env['KVCACHE_OWNER_TOKEN']=token
    Path(log).parent.mkdir(parents=True,exist_ok=True)
    exit_file=str(p)+'.exit'
    if Path(exit_file).exists():raise ValueError('Exit evidence already exists')
    wrapper='bash '+shlex.quote(script)+'; rc=$?; printf "%s\\n" "$rc" > '+shlex.quote(exit_file)+'; exit "$rc"'
    with open(log,'ab') as stream:
        child=subprocess.Popen(['bash','-c',wrapper],stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True,env=env)
    x=identity(child.pid)
    if x['pgid']!=child.pid:raise RuntimeError('Failed to create dedicated process group')
    x.update(token=token,script=str(Path(script).resolve()),log=log)
    record(path,x);return x

def verify(path):
    x=json.loads(Path(path).read_text());current=identity(x['pid'])
    if current['starttime']!=x['starttime'] or current['pgid']!=x['pgid'] or x['pgid']!=x['pid']:raise ValueError('Ownership PID/starttime/PGID mismatch')
    env=Path(f"/proc/{x['pid']}/environ").read_bytes().split(b'\0')
    if ('KVCACHE_OWNER_TOKEN='+x['token']).encode() not in env:raise ValueError('Ownership token mismatch')
    return x

def stop(path,timeout=30):
    p=Path(path)
    if not p.exists():return {'status':'not_started'}
    x=json.loads(p.read_text())
    if not members(x['pgid']):return {'status':'already_exited'}
    try:verify(path)
    except FileNotFoundError:
        if members(x['pgid']):raise RuntimeError('Leader disappeared with unverified remaining group; manual inspection required')
        return {'status':'already_exited'}
    os.killpg(x['pgid'],signal.SIGTERM);deadline=time.monotonic()+timeout
    while members(x['pgid']) and time.monotonic()<deadline:time.sleep(.2)
    if members(x['pgid']):raise TimeoutError('Owned group did not stop after TERM; no unapproved escalation')
    return {'status':'stopped','pid':x['pid'],'pgid':x['pgid']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['start','stop','status']);p.add_argument('--record',required=True);p.add_argument('--script');p.add_argument('--log');a=p.parse_args()
    if a.action=='start':r=start(a.record,a.script,a.log)
    elif a.action=='stop':r=stop(a.record)
    else:r=verify(a.record)
    print(json.dumps(r))
