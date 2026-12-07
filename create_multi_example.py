"""Create offline documentation-address examples; never deploy."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent

def put(path,obj):
 p=ROOT/path
 if p.exists():raise ValueError('Refuse overwrite')
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode())

def target(n,port):return {'host':f'192.0.2.{n}','service_ip':f'192.0.2.{n}','port':port}
def group(id,role,n,count):
 return {'id':id,'role':role,'baseline_script':'prefill' if role=='prefill' else ('decode_2node' if count==2 else 'decode_4node'),
 'device_env':'HIP_VISIBLE_DEVICES','dist_port':5118,'members':[
 dict(target(n+i,30123 if role=='prefill' else 30125),rank=i,device_ids=list(range(8)),**({'bootstrap_port':8998} if role=='prefill' else {})) for i in range(count)]}
d={'id':'example_multi_pd','model':'spark_300b','kind':'pd','example_only':True,
 'baseline_manifest':'models/spark_300b/baselines/cookbook_20261121/manifest.json',
 'master':dict(target(10,50156),metrics_port=9014,metadata_port=8095),
 'store':dict(target(11,50052),http_port=9300),
 'router':dict(target(12,10016),metrics_port=10017),
 'groups':[group('p0','prefill',20,1),group('p1','prefill',21,1),group('d0','decode',30,2)]}
put('models/spark_300b/deployments/example_multi_pd.json',d)
p=json.loads((ROOT/'overlays/l4/profile.json').read_text(encoding='utf-8'))
p['compatible_deployments']=['example_multi_pd'];put('overlays/l4/multi_pd_profile.json',p)
put('experiments/examples/spark300b_multi_pd.json',{'id':'example_multi_pd','mode':'preview','model':'spark_300b',
 'deployment':'models/spark_300b/deployments/example_multi_pd.json','overlay':'overlays/l4/multi_pd_profile.json'})
