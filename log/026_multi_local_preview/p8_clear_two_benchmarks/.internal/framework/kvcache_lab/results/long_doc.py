"""Conservative CSV summary; raw tool outputs remain untouched."""
import csv
import json
import math
from pathlib import Path
import statistics

REQUIRED={'query_ttft_per_prompt','query_input_throughput','warmup_input_throughput','failed_requests','pre_warmup_failed_requests','query_success_empty_requests','warmup_success_empty_requests','query_requests','warmup_requests','query_failed_requests','warmup_failed_requests','query_success_text_requests','warmup_success_text_requests'}

def finite(x):return type(x) in (int,float) and math.isfinite(x)

def warmup_ttft(path):
    if not path.exists():return None
    with path.open(encoding='utf-8-sig',newline='') as f:
        values=[float(r['ttft']) for r in csv.DictReader(f) if r.get('status')=='success_text' and r.get('ttft') not in (None,'','nan')]
    return statistics.mean(values) if values and all(math.isfinite(v) and v>=0 for v in values) else None

def summarize(output,execution,benchmark_dir=None):
    output=Path(output);benchmark_dir=Path(benchmark_dir) if benchmark_dir is not None else output/'benchmark'
    stdout=benchmark_dir/'stdout.log';records=[]
    for line in stdout.read_text(encoding='utf-8',errors='replace').splitlines() if stdout.exists() else []:
        try:value=json.loads(line)
        except ValueError:continue
        if isinstance(value,dict) and 'query_input_throughput' in value:records.append(value)
    raw=records[0] if len(records)==1 else {}
    reasons=[]
    if len(records)!=1:reasons.append('expected exactly one tool summary')
    if not REQUIRED.issubset(raw):reasons.append('required summary fields missing')
    if execution.get('timed_out') or execution.get('returncode')!=0:reasons.append('benchmark failed or timed out')
    if any(raw.get(k,0)!=0 for k in ['failed_requests','pre_warmup_failed_requests','query_success_empty_requests','warmup_success_empty_requests','query_failed_requests','warmup_failed_requests']):reasons.append('failed or empty requests')
    for key in ['query_ttft_per_prompt','query_input_throughput','warmup_input_throughput','query_requests','warmup_requests']:
        if not finite(raw.get(key)) or raw[key]<=0:reasons.append('missing/nonpositive metric: '+key)
    for phase in ['query','warmup']:
        if raw.get(phase+'_success_text_requests')!=raw.get(phase+'_requests'):reasons.append('incomplete successful text samples: '+phase)
    try:wttft=warmup_ttft(benchmark_dir/'warmup_round.csv')
    except (ValueError,KeyError):wttft=None
    if wttft is None:reasons.append('warmup TTFT unavailable')
    row={'validity':'invalid' if reasons else 'valid','limitations':'; '.join(reasons),
         'query_input_throughput_tok_s':raw.get('query_input_throughput'),
         'query_ttft_s':raw.get('query_ttft_per_prompt'),'query_e2e_s':raw.get('query_mean_e2e_s'),
         'warmup_input_throughput_tok_s':raw.get('warmup_input_throughput'),'warmup_ttft_s':wttft,
         'target_ratio':raw.get('hit_miss_ratio'),'actual_query_hit':raw.get('query_actual_cache_hit'),
         'cache_report':raw.get('cache_report'),'returncode':execution.get('returncode'),
         'timed_out':execution.get('timed_out'),'evidence':str(stdout),
         'quality_note':'valid means checked transport/sample metrics, not answer accuracy'}
    # Preserve every raw metric in the summary in addition to selected normalized columns.
    row.update({'raw_'+k:v for k,v in raw.items()})
    with (output/'00_all_result.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader();writer.writerow({k:'unknown' if v is None else v for k,v in row.items()})
    return row
