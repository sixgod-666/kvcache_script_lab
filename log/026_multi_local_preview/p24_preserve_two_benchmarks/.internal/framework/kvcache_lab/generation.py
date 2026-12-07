"""Generate review artifacts only; never execute deployment scripts."""
import difflib
import hashlib
import json
from pathlib import Path
from .catalog import ROOT, load_experiment
from .adapters.shell import adapt

def generate(experiment, output, root=ROOT):
    exp, deployment, overlay, scripts, baseline = load_experiment(experiment, root)
    if 'groups' in deployment:
        return generate_instances(exp, deployment, overlay, scripts, baseline, output)
    if exp.get('overrides'):
        raise ValueError('Scoped overrides require groups deployment schema')
    results = {}
    for role, (name, original) in scripts.items():
        profile = overlay['roles'].get(role)
        result = adapt(original, role, profile) if profile else original
        results[role] = (name, original, result)
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output must be new or empty; existing artifacts are never overwritten')
    output.mkdir(parents=True, exist_ok=True)
    report = {'status': 'PREVIEW_NOT_DEPLOYMENT_VALIDATED', 'experiment': exp,
              'deployment': deployment['id'], 'source_sha256': baseline['source_sha256'],
              'overlay_source_sha256': overlay['source_sha256'],
              'overlay_sha256': hashlib.sha256(json.dumps(overlay, sort_keys=True).encode()).hexdigest(),
              'warnings': overlay['warnings'], 'files': {}}
    for role, (name, original, result) in results.items():
        (output / (role + '.sh')).write_bytes(result.encode())
        diff = ''.join(difflib.unified_diff(original.splitlines(True), result.splitlines(True),
                        fromfile='baseline/' + name + '.sh', tofile='generated/' + role + '.sh'))
        (output / (role + '.diff')).write_bytes(diff.encode())
        report['files'][role] = {'source_script': name, 'changed': original != result,
            'baseline_sha256': hashlib.sha256(original.encode()).hexdigest(),
            'generated_sha256': hashlib.sha256(result.encode()).hexdigest()}
    (output / 'manifest.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    return report


def generate_instances(exp, d, overlay, scripts, baseline, output):
    from .deployment import render
    from .overrides import validate, effective, apply
    overrides = exp.get('overrides', {})
    validate(overrides, d['groups'])
    applied_overrides = {}
    expanded = [(r + '_0', r, scripts[r][0], d[r], None, None) for r in ['master', 'store', 'router']]
    for group in d['groups']:
        for member in sorted(group['members'], key=lambda m: m['rank']):
            expanded.append((group['role']+'_'+group['id']+'_rank'+str(member['rank']),
                             group['role'], group['baseline_script'], member, group, member))
    results=[]
    for instance, role, name, target, group, member in expanded:
        original=scripts[name][1]
        # L4 first; explicit deployment endpoints then win, with all changes in diff.
        patched=adapt(original,role,overlay['roles'][role]) if role in overlay['roles'] else original
        text=render(patched,role,instance,d,group,member)
        if group is not None:
            block, sources = effective(overrides, role, group['id'], instance)
            text = apply(text, block)
            if sources:
                applied_overrides[instance] = {'sources': sources, **block}
        results.append((instance,name,original,text,target))
    output=Path(output)
    if output.exists() and any(output.iterdir()):raise ValueError('Output must be new or empty')
    output.mkdir(parents=True,exist_ok=True)
    for name in ['scripts','diffs','inputs','log']:(output/name).mkdir(exist_ok=True)
    def save_json(name,value):
        (output/name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
    save_json('inputs/experiment.json',exp);save_json('inputs/deployment.json',d);save_json('inputs/overlay.json',overlay)
    report={'status':'PREVIEW_NOT_DEPLOYMENT_VALIDATED','deployment':d['id'],
            'source_sha256':baseline['source_sha256'], 'warnings':[
            'Example IP/device configuration is not a verified live environment',
            'DFS root unresolved; package compatibility and storage attachment not verified',
            'HIP/ROCR visibility and container device mapping require on-site validation',
            'Router repeated backend flags require runtime-version validation',
            'Keep scripts/ and log/ sibling layout when distributing; no services executed'], 'files':{}}
    for instance,name,original,text,target in results:
        (output/'scripts'/f'{instance}.sh').write_bytes(text.encode())
        (output/'diffs'/f'{instance}.diff').write_bytes(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='baseline/'+name,tofile='scripts/'+instance)).encode())
        report['files'][instance]={'source_script':name,'target':target,'sha256':hashlib.sha256(text.encode()).hexdigest()}
    if applied_overrides:
        report['effective_overrides'] = applied_overrides
    save_json('manifest.json',report)
    return report
