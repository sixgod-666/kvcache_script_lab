#!/usr/bin/env bash
set -euo pipefail
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY=localhost,127.0.0.1,192.0.2.12,192.0.2.20,192.0.2.21,192.0.2.30,192.0.2.31
export no_proxy="$NO_PROXY"
exec python3 -m sglang_router.launch_router \
  --host 192.0.2.12 --port 10016 --pd-disaggregation \
  --prefill http://192.0.2.20:30123 8998 \
  --prefill http://192.0.2.21:30123 8998 \
  --decode http://192.0.2.30:30125 \
  --policy round_robin --request-timeout-secs 3600 \
  --worker-startup-timeout-secs 1800 \
  --prometheus-host 192.0.2.12 --prometheus-port 10017
