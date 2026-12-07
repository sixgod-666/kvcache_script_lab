"""Literal, scoped overrides for reviewed P/D shell arrays. Never evaluate shell."""
import re
import shlex

ENV_RESERVED = {'LOCAL_IP','P_IP','MASTER_IP','NODE_RANK','NNODES','PORT','DIST_PORT','DIST_INIT_ADDR','BOOTSTRAP_PORT','LOG_DIR','LOG_FILE','SERVE_LOG','HIP_VISIBLE_DEVICES','ROCR_VISIBLE_DEVICES','CUDA_VISIBLE_DEVICES','MOONCAKE_MASTER','MOONCAKE_TE_META_DATA_SERVER','MOONCAKE_MASTER_METRICS_PORT','MOONCAKE_LOCAL_HOSTNAME','SGLANG_HOST_IP'}
CLI_RESERVED = {'host','port','dist-init-addr','nnodes','node-rank','disaggregation-mode','disaggregation-bootstrap-port','tp-size','dp-size','ep-size','attn-cp-size','moe-dense-tp-size','enable-prefill-cp','enable-dp-attention','enable-dp-lm-head'}

def validate(overrides, groups):
    if not isinstance(overrides,dict) or set(overrides)-{'roles','groups','instances'}:
        raise ValueError('Invalid overrides sections')
    selectors={'roles':{g['role'] for g in groups}, 'groups':{g['id'] for g in groups},
               'instances':{g['role']+'_'+g['id']+'_rank'+str(m['rank']) for g in groups for m in g['members']}}
    for scope, entries in overrides.items():
        if not isinstance(entries,dict):raise ValueError('Override scope must be an object')
        for selector,block in entries.items():
            if selector not in selectors[scope]:raise ValueError('Unknown override selector: '+selector)
            if not isinstance(block,dict) or set(block)-{'env','cli'}:raise ValueError('Invalid override block')
            for kind,values in block.items():
                if not isinstance(values,dict):raise ValueError('env/cli must be objects')
                for key,value in values.items():
                    pattern=r'[A-Za-z_][A-Za-z0-9_]*' if kind=='env' else r'[A-Za-z0-9][A-Za-z0-9_-]*'
                    if not re.fullmatch(pattern,key):raise ValueError('Invalid override key: '+key)
                    if (kind=='env' and (key in ENV_RESERVED or re.fullmatch(r'D\d+_IP',key))) or (kind=='cli' and key in CLI_RESERVED):
                        raise ValueError('Deployment-managed field; modify deployment instead: '+key)
                    if kind=='env':
                        good=isinstance(value,str)
                    else:
                        good=value is None or value is True or isinstance(value,str) or (isinstance(value,list) and bool(value) and all(isinstance(x,str) for x in value))
                    if not good:raise ValueError('Invalid value for '+key+'; CLI false: use null to remove or string "false"')
                    strings=[value] if isinstance(value,str) else value if isinstance(value,list) else []
                    if any(any(c in x for c in '\r\n\x00') for x in strings):raise ValueError('Multiline/NUL value rejected: '+key)

def effective(overrides, role, group, instance):
    result={'env':{},'cli':{}};sources=[]
    for scope,selector in [('roles',role),('groups',group),('instances',instance)]:
        block=overrides.get(scope,{}).get(selector,{})
        if block:
            for kind in result:result[kind].update(block.get(kind,{}))
            sources.append(scope+'/'+selector)
    return result,sources

def apply(script,block):
    if not any(block.values()):return script
    lines=script.splitlines(True)
    anchors=[i for i,line in enumerate(lines) if line.strip()=='SERVER_ARGS=(']
    if len(anchors)!=1:raise ValueError('Overrides require one reviewed SERVER_ARGS array')
    start=anchors[0]
    ends=[i for i in range(start+1,len(lines)) if lines[i].strip()==')']
    if not ends:raise ValueError('Unterminated SERVER_ARGS')
    end=ends[0]
    # Validate all edits before changing the caller's text; modifications are local only.
    for key,value in block['cli'].items():
        hits=[i for i in range(start+1,end) if re.match(r'^\s*--'+re.escape(key)+r'(?:\s|=|$)',lines[i])]
        if len(hits)>1:raise ValueError('Duplicate CLI: '+key)
        if hits:
            tokens=shlex.split(lines[hits[0]],comments=True)
            if any(t.startswith('--') for t in tokens[1:]) or lines[hits[0]].rstrip().endswith('\\'):
                raise ValueError('Unsupported compound CLI line: '+key)
        if value is None:rendered=''
        elif value is True:rendered='  --'+key+'\n'
        else:
            values=value if isinstance(value,list) else [value]
            # = separates even negative/--prefixed literal values from flags.
            rendered='  --'+key+'='+shlex.quote(values[0])+''.join(' '+shlex.quote(v) for v in values[1:])+'\n'
        if hits:lines[hits[0]]=rendered
        elif rendered:lines.insert(end,rendered);end+=1
    additions=[]
    for key,value in block['env'].items():
        hits=[i for i,line in enumerate(lines) if re.match(r'^\s*export\s+'+re.escape(key)+r'=',line)]
        # Reject conflicting shell forms rather than add a potentially ineffective export.
        other=re.search(r'^\s*(?:unset\s+.*\b'+re.escape(key)+r'\b|'+re.escape(key)+r'=)',script,re.M)
        if other or len(hits)>1:raise ValueError('Ambiguous/unset environment: '+key)
        text='export '+key+'='+shlex.quote(value)+'\n'
        if hits:
            i=hits[0]
            if i>=start:raise ValueError('Environment assignment after array: '+key)
            tokens=shlex.split(lines[i],comments=True)
            if len(tokens)!=2:raise ValueError('Unsupported environment assignment: '+key)
            lines[i]=text
        else:additions.append(text)
    lines[start:start]=additions
    return ''.join(lines)
