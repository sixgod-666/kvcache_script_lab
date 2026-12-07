"""Adapter for the existing long_doc_qa.py CLI; no request algorithm changes."""
from urllib.parse import urlsplit
import math

INTS={'document_length','num_documents','output_len','max_inflight_requests','repeat_count','page_size','vocab_size'}
STRINGS={'repeat_mode','hit_miss_ratio','tokenizer','text_source','token_id_pattern','thinking_param'}
BOOLS={'flush_after_warmup','completions','ignore_eos'}
SEEDS={'token_seed','shuffle_seed'}

def build(test, deployment):
    if set(test)-{'type','execution','target','parameters','timeout_seconds'}:raise ValueError('Unknown test field')
    if test['type']!='long_doc_qa':raise ValueError('Unsupported workload')
    e=test['execution']
    from ..configuration import container_value
    container_value(e.get('container'))
    if e.get('container') is not None:
        from pathlib import PurePosixPath
        mount=e.get('output_mount')
        if not isinstance(mount,str) or not mount.startswith('/') or '..' in PurePosixPath(mount).parts:
            raise ValueError('Container benchmark requires explicit absolute output_mount')
    if set(e)-{'host','container','python','tool_path','output_mount','tool_sha256'}:raise ValueError('Unknown benchmark execution field')
    for k in ['host','python','tool_path']:
        if not isinstance(e.get(k),str) or not e[k]:raise ValueError('Missing execution '+k)
    target=test['target']
    if set(target)-{'endpoint_from','base_url','model'}:raise ValueError('Unknown target field')
    if 'base_url' in target and 'endpoint_from' in target:raise ValueError('Choose one endpoint source')
    if 'base_url' in target:url=target['base_url']
    elif target.get('endpoint_from')=='router':url='http://'+deployment['router']['service_ip']+':'+str(deployment['router']['port'])+'/v1'
    else:raise ValueError('Set base_url or endpoint_from=router')
    u=urlsplit(url)
    if u.scheme not in ['http','https'] or not u.hostname or u.username or u.password or u.query or u.fragment:raise ValueError('Invalid base_url')
    if not isinstance(target.get('model'),str) or not target['model']:raise ValueError('Explicit served model required')
    params=test['parameters']
    for k in ['document_length','num_documents','output_len','max_inflight_requests','repeat_count','repeat_mode','page_size','text_source']:
        if k not in params:raise ValueError('Explicit benchmark parameter required: '+k)
    if params.get('text_source')=='random' and not params.get('tokenizer'):raise ValueError('Random text requires explicit tokenizer')
    argv=[e['python'],e['tool_path'],'--base-url',url,'--model',target['model'],'--json-output']
    for k,v in params.items():
        if k in INTS:
            if type(v)!=int or v<=0:raise ValueError('Positive integer required: '+k)
        elif k in SEEDS:
            if type(v)!=int:raise ValueError('Integer seed required')
        elif k in STRINGS:
            if not isinstance(v,str) or not v or any(c in v for c in '\r\n\x00'):raise ValueError('Invalid parameter: '+k)
        elif k in BOOLS:
            if type(v)!=bool:raise ValueError('Boolean required: '+k)
        else:raise ValueError('Unsupported long_doc parameter: '+k)
        flag='--'+k.replace('_','-')
        if k in BOOLS:
            if k=='ignore_eos':argv.append(flag if v else '--no-ignore-eos')
            elif v:argv.append(flag)
        else:argv.extend([flag,str(v)])
    timeout=test.get('timeout_seconds',7200)
    if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not math.isfinite(timeout) or timeout<=0:raise ValueError('Invalid benchmark timeout')
    if params['repeat_mode'] not in ['random','tile','interleave']:raise ValueError('Unsupported repeat_mode')
    if params['text_source'] not in ['random','hi']:raise ValueError('Unsupported text_source')
    return {'argv':argv,'execution':e,'timeout_seconds':timeout,'base_url':url}
