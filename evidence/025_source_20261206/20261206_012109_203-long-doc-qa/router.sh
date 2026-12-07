unset HTTP_PROXY
unset HTTPS_PROXY
unset ALL_PROXY
unset http_proxy
unset https_proxy
unset all_proxy
export NO_PROXY=localhost,127.0.0.1,10.113.129.24,10.113.129.25,10.113.129.26
export no_proxy="${NO_PROXY}"
mkdir -p -- .
nohup python3 -m sglang_router.launch_router \
--prefill http://10.113.129.24:30123 8998 \
--decode http://10.113.129.25:30125 \
--host=10.113.129.24 \
--port=10016 \
--pd-disaggregation \
--policy=round_robin \
--request-timeout-secs=3600 \
--worker-startup-timeout-secs=1800 \
--prometheus-host=10.113.129.24 \
--prometheus-port=10017 \
> 20261206_012109_router.log 2>&1 &
