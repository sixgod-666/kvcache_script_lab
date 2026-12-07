export SGLANG_CUDA_COREDUMP=1
export SGLANG_CUDA_COREDUMP_DIR=/tmp/cuda_coredump
export CUDA_ENABLE_USER_TRIGGERED_COREDUMP=1
export SGLANG_HEALTH_CHECK_TIMEOUT=120
export SGLANG_DISAGGREGATION_BOOTSTRAP_TIMEOUT=2400
export SGLANG_DISAGGREGATION_WAITING_TIMEOUT=2000
export SGLANG_KV_LAYOUT_HCU_FA=0
export TORCH_DEVICE_BACKEND_AUTOLOAD=0
export MC_MS_AUTO_DISC=1
export MC_ENABLE_DEST_DEVICE_AFFINITY=1
export MC_TRANSFER_TIMEOUT=120
export MC_ALLOWED_IBV_DEVICES=shca_0,shca_1,shca_2,shca_3
export MC_TCP_ENABLE_CONNECTION_POOL=True
export MC_SLICE_SIZE=1048576
export NCCL_IB_DISABLE=0
export NCCL_IB_HCA=shca_0,shca_1,shca_2,shca_3
export NCCL_PLUGIN_P2P=ib
export NCCL_NET_PLUGIN=shca
export NCCL_PXN_DISABLE=0
export RCCL_NET_PLANE='shca_0,shca_3|shca_1,shca_2'
export ROCSHMEM_ALLOWED_IBV_DEVICES=shca_0,shca_1,shca_2,shca_3
export ROCSHMEM_TOPO_FILE_FORCE=/guofy/packages/Spark_config/deep_topo.config
export HSA_ENABLE_COREDUMP=1
export USE_DCU_CUSTOM_ALLREDUCE=0
export ALLREDUCE_STREAM_WITH_COMPUTE=1
export HIP_KERNEL_EVENT_SYSTENFENCE=1
export NCCL_MAX_NCHANNELS=16
export NCCL_MIN_NCHANNELS=16
export HIP_H2D_DISABLE_COPY_BUFFER=0
export HIP_D2H_DISABLE_COPY_BUFFER=0
export HIP_H2D_DIRECT_COPY_THRESHOLD=32768
export HIP_H2D_HSAAPI_COPY_THRESHOLD=32768
export HIP_D2H_DIRECT_COPY_THRESHOLD=512
export HIP_D2H_HSAAPI_COPY_THRESHOLD=512
export SGLANG_USE_AITER_AR=0
export PYTORCH_ALLOC_CONF=expandable_segments:True
export MC_IB_PCI_RELAXED_ORDERING=0
export NCCL_SOCKET_IFNAME=ib0
export GLOO_SOCKET_IFNAME=ib0
export MOONCAKE_LOCAL_HOSTNAME=10.113.46.14
export MOONCAKE_MASTER=10.113.46.14:50156
export MOONCAKE_TE_META_DATA_SERVER=http://10.113.46.14:8095/metadata
export MOONCAKE_PROTOCOL=rdma
export MOONCAKE_DEVICE=shca_0,shca_1,shca_2,shca_3
export MOONCAKE_GLOBAL_SEGMENT_SIZE=0gb
export MC_TE_FILTERS=shca_0,shca_1,shca_2,shca_3
export SGLANG_HOST_IP=10.113.46.14
export SGLANG_UVICORN_WORKER_HEALTHCHECK_TIMEOUT=60
export MC_STORE_CLIENT_METRIC=1
export SGLANG_TIMEOUT_KEEP_ALIVE=75
export RDMA_DEVICES=shca_0,shca_1,shca_2,shca_3
export SGLANG_MOONCAKE_READ_PLAN=1
export HIP_VISIBLE_DEVICES=2,3
source /guofy/packages/Spark_config/dcu_host_prepare.sh
mkdir -p -- log
nohup /mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/tools/no_thp_exec_portable_x86_64/no_thp_exec_static /usr/bin/numactl --interleave=all -- env -u MC_FORCE_TCP -u LD_PRELOAD python -m sglang.launch_server \
    --swa-full-tokens-ratio 0.15 \
    --hicache-storage-backend-extra-config '{"extra_backend_tag": "spark-x2.5-4b"}' \
    --extra-metric-labels '{"model_name":"spark-x2.5-4b"}' \
    --disaggregation-bootstrap-port 31821 \
    --tp 2 \
    --model-path /ai_data/models/Spark-X2.5-4B/ \
    --mem-fraction-static 0.85 \
    --enable-metrics \
    --served-model-name spark-x2.5-4b \
    --max-running-requests 12 \
    --tool-call-parser spark \
    --reasoning-parser qwen3 \
    --allow-auto-truncate \
    --enable-cache-report \
    --chat-template /guofy/packages/Spark_config/chat_template.jinja \
    --enable-strict-thinking \
    --attention-backend triton \
    --prefill-attention-backend triton \
    --decode-attention-backend triton \
    --disaggregation-mode prefill \
    --disaggregation-transfer-backend mooncake \
    --disaggregation-ib-device shca_0,shca_1,shca_2,shca_3 \
    --chunked-prefill-size 16384 \
    --log-level info \
    --page-size 64 \
    --watchdog-timeout 300 \
    --soft-watchdog-timeout 120 \
    --host 10.113.46.14 \
    --enable-unified-cache-external-linker \
    --enable-request-time-stats-logging \
    --port 20001 \
> log/03-20261128_020507-prefill-2.log 2>&1 &
