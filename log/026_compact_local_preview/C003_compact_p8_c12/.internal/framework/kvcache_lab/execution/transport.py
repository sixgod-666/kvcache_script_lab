"""Local-host transport. No SSH, jsc, upload, installation, or global process kill."""
import os
from pathlib import Path, PurePosixPath
import signal
import sys
import socket
import subprocess
from ..configuration import container_value

def local_host(host):
    allowed={'localhost','127.0.0.1','::1',socket.gethostname(),socket.getfqdn()}
    try:allowed.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:pass
    if host not in allowed:raise ValueError('Remote transport is not implemented; run on target host: '+host)

def command(argv, execution, cwd, output):
    local_host(execution['host'])
    container=container_value(execution.get('container'))
    if container is None:return list(argv),str(cwd)
    if sys.platform!='linux':raise ValueError('Docker execution requires Linux host; not validated on Windows')
    mount=execution.get('output_mount')
    if not isinstance(mount,str) or not mount.startswith('/') or '..' in PurePosixPath(mount).parts:raise ValueError('Container execution requires explicit absolute output_mount')
    root=Path(output).resolve();wd=Path(cwd).resolve()
    rel=wd.relative_to(root)
    container_cwd=str(PurePosixPath(mount).joinpath(*rel.parts))
    mapped=[]
    for arg in argv:
        # Only map explicit host output paths; tool/model paths are already container paths.
        try:
            p=Path(arg)
            if p.is_absolute() and p.is_relative_to(root):arg=str(PurePosixPath(mount).joinpath(*p.relative_to(root).parts))
        except (OSError,ValueError):pass
        mapped.append(arg)
    return ['docker','exec','-w',container_cwd,container,*mapped],None

class Process:
    def __init__(self,argv,cwd,log):
        self.stream=open(log,'wb')
        try:self.p=subprocess.Popen(argv,cwd=cwd,stdout=self.stream,stderr=subprocess.STDOUT,start_new_session=os.name=='posix')
        except BaseException:self.stream.close();raise
    def poll(self):return self.p.poll()
    def stop(self):
        if self.p.poll() is None:
            if os.name=='posix':os.killpg(self.p.pid,signal.SIGTERM)
            else:self.p.terminate()
            try:self.p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                if os.name=='posix':os.killpg(self.p.pid,signal.SIGKILL)
                else:self.p.kill()
                self.p.wait(timeout=3)
        self.stream.close()
    def close(self):self.stream.close()

def run(argv,execution,cwd,output,log,timeout):
    # Do not offer unverifiable container timeout cleanup as a completed feature.
    if execution.get('container') is not None:raise ValueError('Container benchmark execution is plan-only until owned in-container timeout cleanup is implemented')
    args,wd=command(argv,execution,cwd,output)
    proc=Process(args,wd,log)
    try:
        return {'returncode':proc.p.wait(timeout=timeout),'timed_out':False}
    except subprocess.TimeoutExpired:
        proc.stop();return {'returncode':proc.poll(),'timed_out':True}
    finally:proc.close()
