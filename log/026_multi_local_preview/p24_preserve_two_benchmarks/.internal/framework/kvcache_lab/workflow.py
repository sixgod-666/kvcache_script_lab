"""Plan/run/bench orchestration. Actual execution requires an explicit CLI flag."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import time
from .catalog import ROOT,load_experiment,read_json
from .generation import generate
from .benchmarking.long_doc import build
from .execution import services
from .execution.transport import local_host,run
from .execution.readiness import check,wait
from .results.long_doc import summarize


def json_file(path,value):path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())

def plans(config,output):
    exp,d,overlay,scripts,baseline=load_experiment(config)
    if 'groups' not in d or 'test' not in exp:raise ValueError('Workflow needs groups deployment and test')
    bench=build(exp['test'],d)
    result=[];default=d.get('default_container')
    def add(id,role,target,container=None):
        e={'host':target['host'],'container':target.get('container',container), 'output_mount':target.get('output_mount',d.get('output_mount'))}
        probes=[{'type':'tcp','host':target['service_ip'],'port':target['port']}]
        for key in ['metrics_port','metadata_port','http_port','bootstrap_port']:
            if key in target:probes.append({'type':'tcp','host':target['service_ip'],'port':target[key]})
        if role in ['prefill','router']:probes.append({'type':'http','url':'http://'+target['service_ip']+':'+str(target['port'])+'/v1/models'})
        result.append({'id':id,'phase':'model' if role in ['prefill','decode'] else role,
                       'execution':e,'argv':['bash',str(Path(output).resolve()/'scripts'/(id+'.sh'))],'probes':probes})
    for r in ['master','store','router']:add(r+'_0',r,d[r],default)
    for g in d['groups']:
        for m in g['members']:
            add(g['role']+'_'+g['id']+'_rank'+str(m['rank']),g['role'],m,g.get('container',default))
    return {'services':result,'benchmark':bench,'lifecycle':exp.get('lifecycle',{})}

def prepare(config,output):
    output=Path(output).resolve()
    plan=plans(config,output) # Validate benchmark before any artifact is written.
    generate(config,output)
    (output/'benchmark').mkdir()
    json_file(output/'inputs/config.json',read_json(config))
    json_file(output/'execution_plan.json',plan)
    benchmark=plan['benchmark']
    argv=benchmark['argv']
    # Preserve reviewed command boundaries in a shell view of the same argv.
    from .execution.transport import command
    e=benchmark['execution']
    if e.get('container') is None:
        body='cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/../benchmark" && pwd)"\nexec '+shlex.join(argv)+'\n'
    else:
        # Generation is portable even when Docker is not installed locally.
        from pathlib import PurePosixPath
        mount=e.get('output_mount')
        if not isinstance(mount,str) or not mount.startswith('/'):raise ValueError('Explicit benchmark output_mount required for container')
        body='exec '+shlex.join(['docker','exec','-w',str(PurePosixPath(mount)/'benchmark'),e['container'],*argv])+'\n'
    (output/'scripts/benchmark.sh').write_bytes(('#!/usr/bin/env bash\nset -euo pipefail\n'+body).encode())
    return plan

def execute(plan,output,mode, starter=services.start, runner=run):
    """Injectable transport seam for tests; plan JSON never permits arbitrary fixture mode."""
    output=Path(output);owned={};state={'mode':mode,'status':'starting','stages':[],'owned_pids':{}}
    lifecycle=plan.get('lifecycle',{})
    if set(lifecycle)-{'cleanup_owned','readiness_timeout_seconds'}:raise ValueError('Unknown lifecycle fields')
    cleanup=lifecycle.get('cleanup_owned',False)
    timeout=lifecycle.get('readiness_timeout_seconds',600)
    if type(cleanup)!=bool or type(timeout) not in (int,float) or not 0<timeout<=86400:raise ValueError('Invalid lifecycle policy')
    bench=plan['benchmark'];e=bench['execution']
    def stage(name,status,**fields):
        state['stages'].append({'stage':name,'status':status,**fields});json_file(output/'execution.json',state)
    try:
        local_host(e['host'])
        if e.get('container') is not None:raise ValueError('Docker benchmark execution remains plan-only: owned timeout cleanup not implemented')
        tool=Path(e['tool_path'])
        if not tool.is_file():raise ValueError('Benchmark tool_path not found locally')
        actual=hashlib.sha256(tool.read_bytes()).hexdigest()
        if not e.get('tool_sha256') or actual!=e['tool_sha256']:raise ValueError('Benchmark tool SHA256 must match configured tool_sha256')
        if mode=='run':
            services.preflight(plan['services'],output)
            stage('preflight','passed')
            starter(plan['services'],output,owned,timeout)
            stage('services','ready')
        else:
            import urllib.request
            probe={'type':'http','url':bench['base_url'].rstrip('/')+'/models'}
            wait({},[probe],timeout)
            stage('existing_service','ready')
        for name,p in owned.items():
            if p.poll() is not None:raise RuntimeError('Service exited before benchmark: '+name)
        state['owned_pids']={k:p.p.pid for k,p in owned.items()}
        stage('benchmark','running',argv=bench['argv'])
        outcome=runner(bench['argv'],e,output/'benchmark',output,output/'benchmark/stdout.log',bench['timeout_seconds'])
        stage('benchmark','finished',**outcome)
        row=summarize(output,outcome)
        state['status']='completed' if row['validity']=='valid' else 'invalid'
    except Exception as error:
        state['status']='failed';state['error']=str(error)
        raise
    finally:
        state['owned_pids']={k:p.p.pid for k,p in owned.items()}
        if cleanup:
            for p in owned.values():p.stop()
            state['services']='owned local processes stopped'
        else:
            for p in owned.values():p.close()
            state['services']='owned services retained' if owned else 'no services started'
        json_file(output/'execution.json',state)
    return state
