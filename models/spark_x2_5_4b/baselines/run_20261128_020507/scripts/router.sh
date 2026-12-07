mkdir -p -- log
nohup python -m sglang_router.launch_router \
--prefill http://10.113.46.14:30000 31820 \
--prefill http://10.113.46.14:20001 31821 \
--prefill http://10.113.46.14:20002 31822 \
--prefill http://10.113.46.14:20003 31823 \
--decode http://10.113.46.17:30001 \
--decode http://10.113.46.17:30002 \
--decode http://10.113.46.17:30003 \
--decode http://10.113.46.17:30004 \
--pd-disaggregation \
--health-check-timeout-secs=30 \
--prefill-policy=round_robin \
--decode-policy=round_robin \
--request-timeout-secs=21600 \
--host=10.113.46.14 \
--port=30320 \
--log-level=info \
> log/05-20261128_020507-router.log 2>&1 &
