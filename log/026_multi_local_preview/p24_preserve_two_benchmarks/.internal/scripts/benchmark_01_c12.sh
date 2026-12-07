#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/../benchmark/01_c12" && pwd)"
exec python3 /mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/tools/lmcache_benchmarks/long_doc_qa/long_doc_qa.py --base-url http://10.113.129.24:10016/v1 --model spark --json-output --document-length 65536 --num-documents 1 --output-len 1 --max-inflight-requests 12 --repeat-count 1 --repeat-mode tile --hit-miss-ratio 0.99 --page-size 64 --text-source random --tokenizer /ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed --token-seed 1 --ignore-eos
