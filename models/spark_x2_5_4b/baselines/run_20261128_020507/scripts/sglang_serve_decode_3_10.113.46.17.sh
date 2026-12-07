export SGLANG_HEALTH_CHECK_TIMEOUT=120
export SGLANG_DISAGGREGATION_BOOTSTRAP_TIMEOUT=2400
export SGLANG_DISAGGREGATION_WAITING_TIMEOUT=2000
export PYTHONPATH=/home/aiges/wrappers/nlp/
export MOONCAKE_PROTOCOL=rdma
export RDMA_DEVICES=shca_0,shca_1,shca_2,shca_3
export MOONCAKE_DEVICE=shca_0,shca_1,shca_2,shca_3
export LD_LIBRARY_PATH="/opt/dtk/hip/lib:/opt/dtk/lib:/opt/dtk/dcc/lib:/opt/hyhal/lib:/usr/local/lib/python3.10/dist-packages/amdsmi:$LD_LIBRARY_PATH"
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
export ROCSHMEM_TOPO_FILE_FORCE=/guofy/packages/Spark_config/deep_topo.config
export ROCSHMEM_MAX_NUM_CONTEXTS=60
export PYTORCH_ALLOC_CONF=expandable_segments:True
export MC_IB_PCI_RELAXED_ORDERING=0
export MOONCAKE_GLOBAL_SEGMENT_SIZE=0
export MOONCAKE_MASTER=localhost:50051
export NCCL_SOCKET_IFNAME=ib0
export GLOO_SOCKET_IFNAME=ib0
export SGLANG_TIMEOUT_KEEP_ALIVE=75
export HIP_VISIBLE_DEVICES=4,5
source /guofy/packages/Spark_config/dcu_host_prepare.sh
mkdir -p -- log
nohup /mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/tools/no_thp_exec_portable_x86_64/no_thp_exec_static /usr/bin/numactl --interleave=all -- sglang serve \
    --tp 2 \
    --model-path /ai_data/models/Spark-X2.5-4B/ \
    --mem-fraction-static 0.85 \
    --enable-metrics \
    --served-model-name spark-x2.5-4b \
    --max-running-requests 12 \
    --context-length 1048576 \
    --tool-call-parser spark \
    --reasoning-parser qwen3 \
    --allow-auto-truncate \
    --enable-cache-report \
    --chat-template /guofy/packages/Spark_config/chat_template.jinja \
    --enable-strict-thinking \
    --attention-backend triton \
    --prefill-attention-backend triton \
    --decode-attention-backend triton \
    --disaggregation-mode decode \
    --disaggregation-transfer-backend mooncake \
    --chunked-prefill-size 16384 \
    --extra-metric-labels '{"model_name":"spark-x2.5-4b"}' \
    --disaggregation-ib-device shca_0,shca_1,shca_2,shca_3 \
    --page-size 64 \
    --hicache-storage-backend-extra-config '{"extra_backend_tag": "spark-x2.5-4b"}' \
    --disaggregation-decode-retraction-backup host_pool \
    --hicache-ratio 0.4 \
    --triton-attention-num-kv-splits 128 \
    --log-level info \
    --host 10.113.46.17 \
    --port 30003 \
> log/04-20261128_020507-decode-3.log 2>&1 &
