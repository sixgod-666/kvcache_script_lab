#!/usr/bin/env bash
set -euo pipefail
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY=localhost,127.0.0.1,13.1.12.45,13.1.12.64,13.1.12.65
export no_proxy="$NO_PROXY"
exec python3 -m sglang_router.launch_router \
  --host 13.1.12.45 --port 10016 --pd-disaggregation \
  --prefill http://13.1.12.45:30123 8998 \
  --decode http://13.1.12.64:30125 \
  --policy round_robin --request-timeout-secs 3600 \
  --worker-startup-timeout-secs 1800 \
  --prometheus-host 13.1.12.45 --prometheus-port 10017
