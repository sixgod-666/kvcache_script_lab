"""One-shot explicitly authorized legacy C050 stop. No name-based global kill."""
import os
from pathlib import Path
import signal
import subprocess
import time
import json
RUN='/mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/log/025_300B_regression_20261205/20261206_201759_203-long-doc-qa'

def stop():
    output=subprocess.check_output(['docker','top','300b_1203_yb','-eo','pid,ppid,args'],text=True)
    rows=[]
    for line in output.splitlines()[1:]:
        a=line.split(None,2)
        if len(a)==3:rows.append((int(a[0]),int(a[1]),a[2]))
    roots=[]
    for pid,ppid,args in rows:
        if ('sglang.launch_server' in args or 'mooncake_master ' in args or 'mooncake_client ' in args or args=='sglang::router'):
            cwd=os.readlink(f'/proc/{pid}/cwd');log=os.readlink(f'/proc/{pid}/fd/1')
            if cwd!=RUN or not log.startswith(RUN+'/'):raise RuntimeError('Unconfirmed legacy process '+str(pid))
            stat=Path(f'/proc/{pid}/stat').read_text();start=stat[stat.rindex(')')+2:].split()[19]
            roots.append({'pid':pid,'starttime':start,'args':args,'stdout':log})
    if not roots:raise RuntimeError('No confirmed C050 roots; inspect rather than guess')
    members={r['pid'] for r in roots}
    while True:
        extra={pid for pid,ppid,args in rows if ppid in members}
        if extra.issubset(members):break
        members.update(extra)
    snapshot={}
    for pid in members:
        s=Path(f'/proc/{pid}/stat').read_text();snapshot[pid]=s[s.rindex(')')+2:].split()[19]
    # Record identity before signals; only the verified container descendant set is touched.
    record={'run':RUN,'roots':roots,'members':snapshot}
    destination=Path('/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab/log/026_framework_restart_validation_20261207')
    node=subprocess.check_output(['hostname'],text=True).strip()
    p=destination/('legacy_stop_'+node+'.json')
    with p.open('x') as f:json.dump(record,f,indent=2)
    for pid in sorted(members,reverse=True):
        try:
            s=Path(f'/proc/{pid}/stat').read_text();tokens=s[s.rindex(')')+2:].split()
            if tokens[19]!=snapshot[pid]:raise RuntimeError('PID identity changed')
            os.kill(pid,signal.SIGTERM)
        except FileNotFoundError:pass
    end=time.monotonic()+30
    alive=[]
    while time.monotonic()<end:
        alive=[]
        for pid,start in snapshot.items():
            try:
                s=Path(f'/proc/{pid}/stat').read_text();a=s[s.rindex(')')+2:].split()
                if a[19]==start and a[0]!='Z':alive.append(pid)
            except FileNotFoundError:pass
        if not alive:break
        time.sleep(.5)
    if alive:raise RuntimeError('TERM did not finish; inspect, do not automatically escalate: '+str(alive))
    print(json.dumps({'node':node,'stopped_verified_C050_pids':list(snapshot)}))

if __name__=='__main__':stop()
