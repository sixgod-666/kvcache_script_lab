#!/usr/bin/env bash
set -euo pipefail
exec docker exec -w /workspace/test_output/benchmark 300b_1203_yb python3 /workspace/tools/long_doc_qa.py --base-url http://192.0.2.12:10016/v1 --model spark --json-output --document-length 65536 --num-documents 150 --output-len 1 --max-inflight-requests 12 --repeat-count 1 --repeat-mode tile --hit-miss-ratio 0.99 --page-size 64 --text-source random --tokenizer /model/REPLACE_WITH_ACTUAL_MODEL --token-seed 1 --ignore-eos
