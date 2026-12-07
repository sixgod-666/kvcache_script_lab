"""Normalize one-file configuration without changing the caller's snapshot."""
import copy
import re

CONTAINER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*')

def container_value(value):
    if value is not None and (not isinstance(value,str) or not CONTAINER.fullmatch(value)):
        raise ValueError('container must be a safe nonempty Docker name or null')
    return value

def normalize(raw):
    c=copy.deepcopy(raw)
    if not isinstance(c.get('deployment'),dict):return c
    allowed={'model','baseline','overlay','deployment','defaults','overrides','test','lifecycle','mode','id'}
    if set(c)-allowed:raise ValueError('Unknown unified config fields: '+str(set(c)-allowed))
    d=c['deployment'];d.setdefault('model',c['model']);d.setdefault('id',c.get('id','inline'))
    if 'baseline_manifest' not in d:
        baseline=c['baseline']
        if not re.fullmatch(r'[A-Za-z0-9_-]+',c['model']) or not re.fullmatch(r'[A-Za-z0-9_-]+',baseline):raise ValueError('Unsafe model/baseline id')
        d['baseline_manifest']=f"models/{c['model']}/baselines/{baseline}/manifest.json"
    default=container_value(d.get('default_container'))
    for role in ['master','store','router']:
        d[role]['container']=container_value(d[role].get('container',default))
    o=c.setdefault('overrides',{})
    defaults=c.get('defaults',{})
    for role,block in defaults.items():
        if role not in ['prefill','decode']:raise ValueError('Unknown defaults role')
        if role in o.get('roles',{}):raise ValueError('Use either defaults or overrides.roles for same role')
        o.setdefault('roles',{})[role]=block
    for g in d['groups']:
        inherited=container_value(g.get('container',default))
        if 'overrides' in g:
            if g['id'] in o.get('groups',{}):raise ValueError('Duplicate group override source')
            o.setdefault('groups',{})[g['id']]=g['overrides']
        for m in g['members']:
            m['container']=container_value(m.get('container',inherited))
            if 'overrides' in m:
                name=g['role']+'_'+g['id']+'_rank'+str(m['rank'])
                if name in o.get('instances',{}):raise ValueError('Duplicate member override source')
                o.setdefault('instances',{})[name]=m['overrides']
    c.setdefault('mode','preview')
    return c
