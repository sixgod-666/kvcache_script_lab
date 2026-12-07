"""Prepare NEW local reference assets from archived run evidence; never launches services."""
import hashlib,json,pathlib,re,shlex,sys
ROOT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.catalog import read_json
from kvcache_lab.batch import prepare
SRC=ROOT/'evidence/025_source_20261206/20261206_012109_203-long-doc-qa'
base=ROOT/'models/spark_300b/baselines/cookbook_20261121'
new=ROOT/'models/spark_300b/baselines/025_reference_20261206'
if new.exists():raise ValueError('New reference already exists')
new.mkdir();(new/'scripts').mkdir()
meta=read_json(base/'manifest.json');meta['reference_run']=str(SRC);meta['adaptations']=['Default model path changed to actual 025 model mount; baseline script syntax otherwise retained']
model='/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed'
for name,x in meta['scripts'].items():
 text=(base/x['path']).read_text(encoding='utf-8').replace('/model/300b_1024_ep3_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261021',model)
 (new/x['path']).write_bytes(text.encode());x['sha256']=hashlib.sha256(text.encode()).hexdigest()
(new/'source.md').write_bytes((base/'source.md').read_bytes())
(new/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
names={'master':'mooncake_master.sh','store':'mooncake_client_10.113.129.24.sh','prefill':'sglang_serve_prefill_1_10.113.129.24.sh','decode':'sglang_serve_decode_1_10.113.129.25.sh'}
def literals(text):
 out={}
 for line in text.splitlines():
  match=re.fullmatch(r'export ([A-Za-z_][A-Za-z0-9_]*)=(.*)',line)
  if match and '$' not in match[2] and '`' not in match[2]:
   vals=shlex.split(match[2]);out[match[1]]=vals[0] if len(vals)==1 else ''
 return out
# L4 and CPU/cache-specific values come from actual source scripts, not today's generic template.
p=read_json(ROOT/'overlays/l4/multi_pd_profile.json');p['compatible_deployments']=['025_two_item_validation']
for role in ['master','store','prefill']:
 vals=literals((SRC/names[role]).read_text(encoding='utf-8'))
 env={k:v for k,v in vals.items() if k.startswith(('MOONCAKE_DFS_','MOONCAKE_OFFLOAD_','SGLANG_MOONCAKE_','MC_STORE_','MC_DISABLE_HIP')) or k in ['MOONCAKE_ENABLE_DFS','MOONCAKE_ENABLE_SSD_OFFLOAD','SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE','MOONCAKE_EXT_DIR','SGLANG_TIMEOUT_KEEP_ALIVE','SGLANG_UVICORN_WORKER_HEALTHCHECK_TIMEOUT']}
 p['roles'][role]['env']=env
p['roles']['master']['cli']['eviction_high_watermark_ratio']='0.8'
p['roles']['prefill']['cli'].update({'enable-cache-report':'true','enable-request-time-stats-logging':'true'})
# CLI feature flags must remain bare for Prefill, while master keeps explicit true.
p['source_run']=str(SRC);p['warnings']=['Reference values imported from actual C002 scripts; not generic L4 defaults']
profile=ROOT/'overlays/l4/025_reference_profile.json';profile.write_text(json.dumps(p,indent=2),encoding='utf-8')
c=read_json(ROOT/'configs/examples/spark300b_long_doc.json');d=c['deployment'];d['id']='025_two_item_validation';d['baseline_manifest']='models/spark_300b/baselines/025_reference_20261206/manifest.json'
d['default_container']='300b_1203_yb';d.pop('output_mount',None)
for r in ['master','store','router']:d[r]['host']=d[r]['service_ip']='10.113.129.24'
pgroup=d['groups'][0];pgroup['id']='p0';pgroup['members'][0]['host']=pgroup['members'][0]['service_ip']='10.113.129.24';pgroup['overrides']={'cli':{'max-running-requests':'8'}}
dgroup=d['groups'][2]
for i,m in enumerate(dgroup['members']):m['host']=m['service_ip']='10.113.129.'+str(25+i)
d['groups']=[pgroup,dgroup]
# Exposed Store variable; avoid baseline default 256gb drift vs actual 50GB.
p['roles']['store']['env']['STORE_GLOBAL_SEGMENT_SIZE']='50GB'
profile.write_text(json.dumps(p,indent=2),encoding='utf-8')
c['overlay']='overlays/l4/025_reference_profile.json';c['baseline']='025_reference_20261206'
c['defaults']={'prefill':{'env':{'IB_DEVICES':'shca_0,shca_1,shca_2,shca_3'}},'decode':{'cli':{'enable-cache-report':True}}}
c['test']['execution'].update(host='10.113.129.24',container='300b_1203_yb',tool_path='/mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/tools/lmcache_benchmarks/long_doc_qa/long_doc_qa.py')
c['test']['parameters'].update(num_documents=1,tokenizer=model,max_inflight_requests=12)
c['test']['execution'].pop('output_mount',None)
batch={'base':c,'policy':{'cache':'clear','on_benchmark_failure':'continue'},'items':[
 {'name':'first_p8_c12_docs1','patch':{}},
 {'name':'last_p24_c24_docs1','patch':{'deployment':{'groups':[dict(pgroup,overrides={'cli':{'max-running-requests':'24'}}),dgroup]},'test':{'parameters':{'max_inflight_requests':24}}}}]}
config=ROOT/'configs/025_two_item_validation.json';config.write_text(json.dumps(batch,indent=2),encoding='utf-8')
print('CONFIG_PREPARED',config)
