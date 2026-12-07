"""Explicit file catalog; deployment metadata does not replace original scripts."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def resolve(root, reference):
    path = (Path(root) / reference).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError('Reference escapes catalog root: ' + reference)
    if not path.is_file():
        raise ValueError('Missing catalog file: ' + reference)
    return path

def load_experiment(path, root=ROOT):
    from .configuration import normalize
    exp = normalize(read_json(path))
    if exp.get('mode') != 'preview':
        raise ValueError('Only preview mode is implemented')
    if isinstance(exp['deployment'], dict):
        deploy = exp['deployment']
    else:
        deploy_path = resolve(root, exp['deployment'])
        deploy = read_json(deploy_path)
    if deploy['model'] != exp['model']:
        raise ValueError('Model/deployment mismatch')
    if 'groups' in deploy:
        from .deployment import validate
        validate(deploy)
        roles = {r: r for r in ['master', 'store', 'router']}
        roles.update({g['baseline_script']: g['baseline_script'] for g in deploy['groups']})
    else:
        roles = deploy['scripts']
        if set(roles) != {'master', 'store', 'prefill', 'decode', 'router'}:
            raise ValueError('Deployment must select exactly one decode and all PD roles')
    baseline = resolve(root, deploy['baseline_manifest'])
    meta = read_json(baseline)
    scripts = {}
    for role, name in roles.items():
        if name not in meta['scripts']:
            raise ValueError('Unknown baseline script: ' + name)
        p = resolve(baseline.parent, meta['scripts'][name]['path'])
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != meta['scripts'][name]['sha256']:
            raise ValueError('Baseline hash mismatch: ' + name)
        scripts[role] = (name, data.decode('utf-8'))
    overlay_path = resolve(root, exp['overlay'])
    overlay = read_json(overlay_path)
    if deploy['id'] not in overlay['compatible_deployments']:
        raise ValueError('Overlay compatibility not declared for deployment')
    available_roles = {'master', 'store', 'router', 'prefill', 'decode'} if 'groups' in deploy else set(roles)
    if not set(overlay['roles']).issubset(available_roles):
        raise ValueError('Overlay references absent role')
    return exp, deploy, overlay, scripts, meta
