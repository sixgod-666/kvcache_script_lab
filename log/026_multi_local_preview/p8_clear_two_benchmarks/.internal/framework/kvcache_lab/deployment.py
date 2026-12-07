"""Reviewed Spark baseline instance expansion; no SSH or service execution."""
import ipaddress
import re
import shlex

EXPECTED={'prefill':1,'decode_2node':2,'decode_4node':4}

def validate(d):
    ids=set();devices=set();ports=set()
    def address(x):
        ipaddress.IPv4Address(x['host']);ipaddress.IPv4Address(x['service_ip'])
    def port(x,key):
        value=x[key]
        if type(value)!=int or not 1<=value<=65535:raise ValueError('Invalid port: '+key)
        # Conservatively reserve host-wide, even across different service interfaces.
        token=(x['host'],value)
        if token in ports:raise ValueError('Host port collision: '+str(token))
        ports.add(token)
    for role,keys in [('master',['port','metrics_port','metadata_port']),('store',['port','http_port']),('router',['port','metrics_port'])]:
        address(d[role])
        for key in keys:port(d[role],key)
    for group in d['groups']:
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',group['id']) or group['id'] in ids:raise ValueError('Invalid/duplicate group id')
        ids.add(group['id']); name=group['baseline_script']
        if name not in EXPECTED:raise ValueError('Unsupported baseline topology')
        role=group['role']
        if role not in ['prefill','decode'] or (role=='prefill')!=(name=='prefill'):raise ValueError('Role/baseline mismatch')
        ms=group['members']
        if len(ms)!=EXPECTED[name] or sorted(m['rank'] for m in ms)!=list(range(len(ms))):raise ValueError('Invalid member count/ranks')
        if group['device_env'] not in ['HIP_VISIBLE_DEVICES','ROCR_VISIBLE_DEVICES','CUDA_VISIBLE_DEVICES']:raise ValueError('Unsupported device visibility variable')
        first=min(ms,key=lambda m:m['rank'])
        port(dict(first,dist_port=group['dist_port']),'dist_port')
        for m in ms:
            address(m);port(m,'port')
            if role=='prefill':port(m,'bootstrap_port')
            cards=m['device_ids']
            if len(cards)!=8 or len(set(cards))!=8 or any(type(c)!=int or c<0 for c in cards):raise ValueError('This baseline requires eight distinct visible devices per member')
            for card in cards:
                token=(m['host'],card)
                if token in devices:raise ValueError('Host device overlap: '+str(token))
                devices.add(token)
    if not all(any(g['role']==r for g in d['groups']) for r in ['prefill','decode']):raise ValueError('PD requires P and D groups')

def set_env(script,key,value,required=True):
    pat=r'^export '+re.escape(key)+r'=.*$'
    matches=list(re.finditer(pat,script,re.M))
    line='export '+key+'='+shlex.quote(str(value))
    if len(matches)>1:raise ValueError('Ambiguous export '+key)
    if matches:return re.sub(pat,lambda _:line,script,flags=re.M)
    if required:raise ValueError('Missing reviewed export '+key)
    anchor='cd "$SCRIPT_DIR"'
    if script.count(anchor)!=1:raise ValueError('No unique environment insertion anchor')
    return script.replace(anchor,anchor+'\n'+line,1)

def render(original,role,instance,d,group=None,member=None):
    s=original
    def env(k,v,required=True):
        nonlocal s
        s=set_env(s,k,v,required)
    if role=='router':
        r=d['router'];ips=[m['service_ip'] for g in d['groups'] for m in g['members']]
        endpoints=[]
        for g in d['groups']:
            m=min(g['members'],key=lambda x:x['rank'])
            flag='--prefill' if g['role']=='prefill' else '--decode'
            endpoints.append('  '+flag+' http://'+m['service_ip']+':'+str(m['port'])+((' '+str(m['bootstrap_port'])) if flag=='--prefill' else '')+' \\\n')
        return ('#!/usr/bin/env bash\nset -euo pipefail\nunset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy\n'
                +'export NO_PROXY='+shlex.quote(','.join(dict.fromkeys(['localhost','127.0.0.1',r['service_ip']]+ips)))+'\nexport no_proxy="$NO_PROXY"\n'
                +'exec python3 -m sglang_router.launch_router \\\n  --host '+r['service_ip']+' --port '+str(r['port'])+' --pd-disaggregation \\\n'+''.join(endpoints)
                +'  --policy round_robin --request-timeout-secs 3600 \\\n  --worker-startup-timeout-secs 1800 \\\n  --prometheus-host '+r['service_ip']+' --prometheus-port '+str(r['metrics_port'])+'\n')
    # Insert a portable per-instance log destination before its first use.
    s=s.replace('cd "$SCRIPT_DIR"','cd "$SCRIPT_DIR"\nexport LOG_DIR="${SCRIPT_DIR}/../log/'+instance+'"',1)
    master=d['master'];store=d['store']
    if role=='master':
        for k,v in {'NODE_IP':master['service_ip'],'MASTER_BIND_HOST':master['service_ip'],'MASTER_PORT':master['port'],'MASTER_METRICS_PORT':master['metrics_port'],'METADATA_BIND_HOST':master['service_ip'],'METADATA_PORT':master['metadata_port']}.items():env(k,v)
    elif role=='store':
        for k,v in {'NODE_IP':store['service_ip'],'MASTER_HOST':master['service_ip'],'MASTER_PORT':master['port'],'METADATA_PORT':master['metadata_port'],'STORE_BIND_HOST':store['service_ip'],'STORE_PORT':store['port'],'STORE_HTTP_PORT':store['http_port']}.items():env(k,v)
    else:
        ms=sorted(group['members'],key=lambda x:x['rank']);m=member
        for k,v in {'NODE_RANK':m['rank'],'NNODES':len(ms),'MASTER_IP':ms[0]['service_ip'],'PORT':m['port'],'DIST_PORT':group['dist_port'],'DIST_INIT_ADDR':ms[0]['service_ip']+':'+str(group['dist_port'])}.items():env(k,v)
        if role=='decode':
            for i,x in enumerate(ms):env('D'+str(i)+'_IP',x['service_ip'])
            # This reviewed baseline conditionally defines LOCAL_IP in its rank case.
            anchor='# ============================ 3. 模型'
            at=s.find(anchor)
            if at<0:raise ValueError('Missing post-rank anchor')
            s=s[:at]+'export LOCAL_IP='+m['service_ip']+'\n'+s[at:]
        else:env('LOCAL_IP',m['service_ip']);env('BOOTSTRAP_PORT',m['bootstrap_port'])
        # Set every P_IP occurrence used by this baseline, including 4-node decode defaults.
        if re.search(r'^export P_IP=',s,re.M):env('P_IP',next(g for g in d['groups'] if g['role']=='prefill')['members'][0]['service_ip'] if role=='decode' else m['service_ip'])
        env(group['device_env'],','.join(map(str,m['device_ids'])),False)
        if re.search(r'^export MOONCAKE_MASTER=',s,re.M):env('MOONCAKE_MASTER',master['service_ip']+':'+str(master['port']))
        if re.search(r'^export MOONCAKE_TE_META_DATA_SERVER=',s,re.M):env('MOONCAKE_TE_META_DATA_SERVER','http://'+master['service_ip']+':'+str(master['metadata_port'])+'/metadata')
        if role=='prefill':env('MOONCAKE_LOCAL_HOSTNAME',m['service_ip'])
        # Replace only LOG_DIR default; do not allow baseline to redirect to a shared log.
        s=re.sub(r'^export LOG_DIR=.*$',lambda _:'export LOG_DIR="${SCRIPT_DIR}/../log/'+instance+'"',s,flags=re.M)
        if role=='prefill':env('MOONCAKE_MASTER_METRICS_PORT',master['metrics_port'])
    return s
