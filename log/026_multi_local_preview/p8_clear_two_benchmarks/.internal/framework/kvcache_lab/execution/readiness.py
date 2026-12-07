"""Bounded readiness checks, no inference requests."""
import socket
import time
import urllib.request

def check(probe):
    try:
        if probe['type']=='tcp':
            with socket.create_connection((probe['host'],probe['port']),timeout=0.5):return True
        if probe['type']=='http':
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(probe['url'],timeout=0.5) as response:
                return response.status==200
        raise ValueError('Unsupported readiness probe')
    except (OSError,urllib.error.URLError):return False

def wait(processes, probes, timeout, interval=0.1):
    end=time.monotonic()+timeout
    while True:
        for name,p in processes.items():
            if p.poll() is not None:raise RuntimeError('Service exited before ready: '+name)
        if all(check(p) for p in probes):return
        if time.monotonic()>=end:raise TimeoutError('Service readiness timeout')
        time.sleep(interval)
