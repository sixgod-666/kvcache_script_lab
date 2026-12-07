"""New public config references. Does not execute or replace old outputs."""
from pathlib import Path
import copy,json
R=Path(__file__).resolve().parent
batch=json.loads((R/'configs/025_two_item_validation.json').read_text(encoding='utf-8'))
base=batch['base'];service=copy.deepcopy(base);test=service.pop('test')

def put(path,obj):
 p=R/path;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,indent=2,ensure_ascii=False);f.write('\n')
root='/mnt/DFS_test4/yb_space/xpro/kvcache_script_lab/log/026_framework_restart_validation_20261207'
items=[]
for upper,concurrency,name in [(8,12,'C003_compact_p8_c12'),(24,24,'C004_compact_p24_c24')]:
 s=copy.deepcopy(service)
 s['deployment']['groups'][0]['overrides']['cli']['max-running-requests']=str(upper)
 w=copy.deepcopy(test);w['parameters']['max_inflight_requests']=concurrency
 w['execution']['output_mount']=root+'/'+name
 sp=f'configs/service/spark300b_p{upper}.json';wp=f'configs/workload/longdoc_64k_1doc_c{concurrency}.json'
 put(sp,s);put(wp,{'test':w})
 items.append({'name':name,'service_config':sp,'workload_config':wp,'output_dir':root+'/'+name})
put('configs/batches/026_compact_validation.json',{'policy':{'cache':'clear','on_benchmark_failure':'continue'},'items':items})
print('CREATED_TWO_PUBLIC_SERVICE_AND_WORKLOAD_CONFIGS_AND_REFERENCE_BATCH')
