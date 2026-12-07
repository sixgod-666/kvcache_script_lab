"""One-shot local catalog migration. Preserves legacy code and artifact bytes."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
ROOT = Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('legacy',ROOT/'src/generate.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)

def put(path, data):
    p=ROOT/path
    if p.exists(): raise ValueError('Refuse overwrite: '+str(p))
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data if isinstance(data,bytes) else data.encode())

def js(path,value):
    put(path,json.dumps(value,ensure_ascii=False,indent=2)+'\n')

source=(ROOT/'baseline/cookbook.md').read_bytes()
l4=(ROOT/'profiles/L4_source.conf').read_bytes()
base=Path('models/spark_300b/baselines/cookbook_20261121')
put(base/'source.md',source)
meta={'source_sha256':hashlib.sha256(source).hexdigest(),'scripts':{}}
for name,text in g.extract(source.decode('utf-8-sig')).items():
    put(base/'scripts'/f'{name}.sh',text)
    meta['scripts'][name]={'path':f'scripts/{name}.sh','sha256':hashlib.sha256(text.encode()).hexdigest()}
js(base/'manifest.json',meta)
put('overlays/l4/source.conf',l4)
profile={'id':'l4_import_v1','source_sha256':hashlib.sha256(l4).hexdigest(),
         'compatible_deployments':['pd_cp8ep8_dp16ep16','pd_cp8ep8_dp16ep32'],
         'roles':g.load_profile(ROOT/'profiles/L4_source.conf'),
         'warnings':['DFS root unresolved: __DFS_CACHE_ROOT__', 'Master/Store require external LOG_DIR',
                     'Router addresses differ from P/D defaults', 'Runtime package compatibility not verified',
                     'MOONCAKE_EXT_DIR temporary path excluded; optional observability not enabled',
                     'Baseline cache attachment completeness not verified; no services or cleanup executed']}
js('overlays/l4/profile.json',profile)
for suffix,decode in [('dp16ep16','decode_2node'),('dp16ep32','decode_4node')]:
    name='pd_cp8ep8_'+suffix
    js(f'models/spark_300b/deployments/{name}.json',{'id':name,'model':'spark_300b','kind':'pd',
       'baseline_manifest':(base/'manifest.json').as_posix(),
       'scripts':{'master':'master','store':'store','prefill':'prefill','decode':decode,'router':'router'},
       'instances':{'master':1,'store':1,'prefill':1,'decode':2 if decode=='decode_2node' else 4,'router':1},
       'note':'Logical topology only; actual node/container mapping unresolved. Store count is baseline block selection, not validated deployment.'})
    js(f'experiments/examples/spark300b_l4_{suffix}.json',{'id':f'spark300b_l4_{suffix}',
        'mode':'preview','model':'spark_300b','deployment':f'models/spark_300b/deployments/{name}.json',
        'overlay':'overlays/l4/profile.json'})
# Mechanical extraction of reviewed functions; do not alter their behavior.
old=(ROOT/'src/generate.py').read_text(encoding='utf-8')
put('src/kvcache_lab/adapters/shell.py','"""Finite shell adapter, not a general-purpose shell parser."""\nimport re\nimport shlex\n'+old[old.index('MAPPING ='):old.index('def sha')]+old[old.index('def adapt('):old.index('def generate(')])
put('src/kvcache_lab/adapters/spark_cookbook.py','"""Explicit six-block Spark300B cookbook importer."""\nimport re\nROLES='+repr(g.ROLES)+'\n'+old[old.index('def extract('):old.index('def load_profile(')])
for path in ['src/kvcache_lab/__init__.py','src/kvcache_lab/adapters/__init__.py']:
    put(path,'')
# Keep old entry points and outputs intact inside one explicitly legacy subtree.
legacy=ROOT/'artifacts/legacy/v0_1'
legacy.mkdir(parents=True,exist_ok=False)
for name in ['baseline','profiles','output']:
    shutil.move(str(ROOT/name),str(legacy/name))
(legacy/'src').mkdir()
shutil.move(str(ROOT/'src/generate.py'),str(legacy/'src/generate.py'))
(legacy/'tests').mkdir()
shutil.move(str(ROOT/'tests/test_generate.py'),str(legacy/'tests/test_generate.py'))
shutil.move(str(ROOT/'sync_preview.py'),str(legacy/'sync_preview.py'))
assert (ROOT/base/'source.md').read_bytes()==source
assert (ROOT/'overlays/l4/source.conf').read_bytes()==l4
print('LOCAL_MIGRATION_PASS; legacy originals retained')
