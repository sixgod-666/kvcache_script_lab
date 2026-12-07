"""Local example conversion, no server connection."""
import hashlib,json,pathlib
R=pathlib.Path(__file__).resolve().parents[1]
d=json.loads((R/'models/spark_300b/deployments/example_multi_pd.json').read_text(encoding='utf-8'))
d['default_container']='300b_1203_yb'
d['output_mount']='/workspace/test_output'
d['groups'][0]['overrides']={'cli':{'max-running-requests':'8'}}
d['groups'][1]['overrides']={'cli':{'max-running-requests':'12'}}
p=pathlib.Path('D:/projects/01_kvcache_test/kvcache_auto_test/kvcache_auto_test_small_new/kvcache_auto_test/tools/lmcache_benchmarks/long_doc_qa/long_doc_qa.py')
c={'model':'spark_300b','baseline':'cookbook_20261121','overlay':'overlays/l4/multi_pd_profile.json','deployment':d,
   'defaults':{'prefill':{'env':{'SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE':'128'}}},
   'test':{'type':'long_doc_qa','execution':{'host':'192.0.2.20','container':'300b_1203_yb','python':'python3',
       'tool_path':'/workspace/tools/long_doc_qa.py','tool_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'output_mount':'/workspace/test_output'},
       'target':{'endpoint_from':'router','model':'spark'},
       'parameters':{'document_length':65536,'num_documents':150,'output_len':1,'max_inflight_requests':12,
          'repeat_count':1,'repeat_mode':'tile','hit_miss_ratio':'0.99','page_size':64,'text_source':'random',
          'tokenizer':'/model/REPLACE_WITH_ACTUAL_MODEL','token_seed':1,'ignore_eos':True,'flush_after_warmup':False},'timeout_seconds':7200},
   'lifecycle':{'cleanup_owned':False,'readiness_timeout_seconds':600}}
p=R/'configs/examples/spark300b_long_doc.json';p.parent.mkdir(parents=True,exist_ok=True)
if p.exists():raise ValueError('Refuse overwrite')
p.write_bytes((json.dumps(c,ensure_ascii=False,indent=2)+'\n').encode())
print('EXAMPLE_ONLY_NO_EXECUTION')
