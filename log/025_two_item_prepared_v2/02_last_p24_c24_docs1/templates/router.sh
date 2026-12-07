#!/usr/bin/env bash
set -euo pipefail
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY=localhost,127.0.0.1,10.113.129.24,10.113.129.25,10.113.129.26
export no_proxy="$NO_PROXY"
exec python3 -m sglang_router.launch_router \
  --host 10.113.129.24 --port 10016 --pd-disaggregation \
  --prefill http://10.113.129.24:30123 8998 \
  --decode http://10.113.129.25:30125 \
  --policy round_robin --request-timeout-secs 3600 \
  --worker-startup-timeout-secs 1800 \
  --prometheus-host 10.113.129.24 --prometheus-port 10017
