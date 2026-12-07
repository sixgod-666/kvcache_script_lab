"""Start only explicitly planned local-host services; never stop unrelated processes."""
from pathlib import Path
from .transport import local_host,command,Process
from .readiness import wait
import socket

def preflight(plans, output):
    for p in plans:
        local_host(p['execution']['host'])
        if p['execution'].get('container') is not None:
            raise ValueError('Docker service execution is plan-only pending owned in-container process supervision')
        command(p['argv'],p['execution'],output,output)
        for probe in p['probes']:
            if probe['type']=='tcp':
                # Connectivity failure is not proof of a free local listening port.
                s=socket.socket()
                try:s.bind((probe['host'],probe['port']))
                finally:s.close()

def start(plans,output,owned,timeout=600):
    for phase in ['master','store','model','router']:
        current={};probes=[]
        for p in plans:
            if p['phase']!=phase:continue
            args,cwd=command(p['argv'],p['execution'],output,output)
            proc=Process(args,cwd,Path(output)/'log'/(p['id']+'.stdout.log'))
            owned[p['id']]=proc;current[p['id']]=proc;probes.extend(p['probes'])
        if current:wait(owned,probes,timeout)
