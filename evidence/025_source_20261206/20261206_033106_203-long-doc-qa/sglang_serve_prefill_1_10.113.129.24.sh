export MC_DISABLE_HIP=1
export MOONCAKE_EXT_DIR=/guofy/packages/1203/mooncake/1227so/private/dist/
export MOONCAKE_DFS_BUCKET_CAPACITY=4294967296
export MC_STORE_DFS_READ_TRACE=1
export MOONCAKE_ENABLE_DFS=1
export MOONCAKE_DFS_FS_ADAPTER=posix
export MOONCAKE_DFS_ROOT_DIR=/mnt/DFS_test4/yb_space/dfs_300B_14
export MOONCAKE_DFS_ALLOCATOR_TYPE=bucket
export MOONCAKE_ENABLE_SSD_OFFLOAD=1
export MOONCAKE_OFFLOAD_STORAGE_BACKEND_DESCRIPTOR=distributed_storage_backend
export MOONCAKE_OFFLOAD_FILE_STORAGE_PATH=/mnt/DFS_test4/yb_space/dfs_300B_14
export MOONCAKE_DFS_BATCH_READ_THREADS=32
export SGLANG_UVICORN_WORKER_HEALTHCHECK_TIMEOUT=60
export MOONCAKE_DFS_FORCE_ONE_REPLICA=True
export MOONCAKE_DFS_BATCH_READ_MERGE_ENABLED=1
export MC_STORE_MEMCPY=1
export SGLANG_MOONCAKE_FINAL_POLL_TIMEOUT_MS=0
export MOONCAKE_OFFLOAD_LOCAL_BUFFER_SIZE_BYTES=1048576
export SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE=128
export SGLANG_MOONCAKE_ENABLE_PREFETCH_BATCHING=1
export SGLANG_TIMEOUT_KEEP_ALIVE=75
export SGLANG_MOONCAKE_SESSION_REFRESH_AGE_S=5
export MOONCAKE_MASTER_METRICS_PORT="${MOONCAKE_MASTER_METRICS_PORT:-9014}"
export SGLANG_MOONCAKE_LOCAL_BUFFER_SIZE=1073741824
export MC_STORE_DFS_UNIFIED_BUFFER_SIZE_BYTES=12884901888
export NODE_RANK=0
export NNODES=1
export LOCAL_IP=10.113.129.24
export P_IP=10.113.129.24
export MASTER_IP=10.113.129.24
export PORT="${PORT:-30123}"
export DIST_PORT="${DIST_PORT:-5118}"
export BOOTSTRAP_PORT="${BOOTSTRAP_PORT:-8998}"
export DIST_INIT_ADDR=10.113.129.24:5118
export MODEL_PATH=/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed
export CHAT_TEMPLATE=/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/Spark-ChatTemplate_1024_infer.jinja
export DRAFT_MODEL_PATH=/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/draft
export ROCSHMEM_TOPO_FILE_FORCE="${ROCSHMEM_TOPO_FILE_FORCE:-/root/topo.config}"
export NET_IFACE="${NET_IFACE:-ib0}"
export NCCL_SOCKET_IFNAME="${NET_IFACE}"
export GLOO_SOCKET_IFNAME="${NET_IFACE}"
export NCCL_IB_HCA="${IB_DEVICES}"
export ROCSHMEM_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export MC_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export SGLANG_HOST_IP=10.113.129.24
export NO_PROXY=localhost,127.0.0.1,10.113.129.24
export HIPBLASLT_TUNING_OVERRIDE_FILE=/root/gemm_gfx936/gfx936_hipblaslt_manual.csv
export SGLANG_PERF_NATIVE_BF16_ROPE=1
export ROCBLAS_TENSILE_LIBPATH=/root/gemm_gfx936/library_gpu5
export SGLANG_DSPARK_SWA_KV_POOL_TARGET_BOOST=1
export SGLANG_DSA_HCU_MAIN_KV_CP_OVERLAP=1
export SGLANG_DSA_FUSED_CP_METADATA=1
export SGLANG_DSA_FUSED_RMS_CLAMP_OUTPUT=1
export SGLANG_DSA_STRIDED_RMS_INPUT=1
export SGLANG_DSA_ROPE_PACKED_Q_OUTPUT=1
export SGLANG_DSA_MQA_SAMPLED_TOPK=1
export SGLANG_DSA_MQA_DIRECT_EMIT=1
export SGLANG_DSA_PREFILL_PHYSICAL_KV=1
export SGLANG_DSA_PREFILL_LAZY_INDEX_K_WORKSPACE=1
export SGLANG_DSA_PREFILL_KV_WORKSPACE_ROUND=1
export SGLANG_PERF_PREFILL_SHARED_OVERLAP=0
export SGLANG_PERF_SHARED_EXPERT_OVERLAP=0
export SGLANG_ENABLE_CP_V2=0
export SGLANG_DSV4_HCU_USE_BF16_FLASH_MLA=0
export SGLANG_DSV4_HCU_USE_LIGHTOP_BF16_GATHER=0
export SGLANG_USE_1STAGE_ALLREDUCE=1
export LIGHTOP_MQA_LOGITS_BETA=1
export SGLANG_DSA_MQA_LOGITS_FREE_MEM_FRACTION=0.1
export SGLANG_KV_LAYOUT_HCU_FA=0
export PYTORCH_ALLOC_CONF=expandable_segments:True
export MOONCAKE_MASTER=10.113.129.24:50156
export MOONCAKE_TE_META_DATA_SERVER=http://10.113.129.24:8095/metadata
export MOONCAKE_CHECK_SERVER=true
export MOONCAKE_STANDALONE_STORAGE=false
export MOONCAKE_TENANT_ID=spark_main_w4a8_dspark_w8a8_20261021
export MOONCAKE_LOCAL_HOSTNAME=10.113.129.24
export MOONCAKE_PROTOCOL=rdma
export MOONCAKE_DEVICE="${IB_DEVICES}"
export MOONCAKE_GLOBAL_SEGMENT_SIZE=0gb
export RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"
export LOG_DIR=log/p
export LOG_FILE="${LOG_DIR}/service_${RUN_ID}.log"
export PYTHONPYCACHEPREFIX="${PYTHONPYCACHEPREFIX:-/tmp/spark-delivery-pycache/${RUN_ID}/${HOSTNAME}}"
export TRITON_CACHE_DIR="${TRITON_CACHE_DIR:-/tmp/sglang-p-triton/${RUN_ID}}"
export IB_DEVICES="${IB_DEVICES:-shca_0,shca_1,shca_2,shca_3}"
export no_proxy="${NO_PROXY}"
export SGLANG_RC2_P_BROADCAST_MEMORYVIEW=1
export SGLANG_RC2_P_CONTROL_TENSOR_REUSE=1
export SGLANG_RC2_P_IDLE_HEAP_TRIM=1
unset CUDA_HOME
unset NCCL_IB_GID_INDEX
unset SGLANG_ENABLE_DETERMINISTIC_INFERENCE
unset SGLANG_DISAGGREGATION_ALL_CP_RANKS_TRANSFER
unset HTTP_PROXY
unset HTTPS_PROXY
unset ALL_PROXY
unset http_proxy
unset https_proxy
unset all_proxy
unset SGLANG_DEEPEP_BF16_DISPATCH
unset SGLANG_HICACHE_MOONCAKE_CONFIG_PATH
unset LIGHTOP_W8A8_TUNING_FILE
mkdir -p -- "${LOG_DIR}" "${TRITON_CACHE_DIR}"
mkdir -p -- log/p
nohup python3 -m sglang.launch_server \
    --disaggregation-mode prefill \
    --disaggregation-transfer-backend mooncake \
    --enable-dsa-cache-layer-split \
    --enable-unified-cache-external-linker \
    --disaggregation-bootstrap-port 8998 \
    --disaggregation-ib-device shca_0,shca_1,shca_2,shca_3 \
    --model-path /ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed \
    --allow-auto-truncate \
    --context-length 1048576 \
    --trust-remote-code \
    --served-model-name spark \
    --host 10.113.129.24 \
    --port 30123 \
    --tp-size 8 \
    --attn-cp-size 8 \
    --enable-prefill-cp \
    --cp-strategy interleave \
    --ep-size 8 \
    --moe-a2a-backend megamoe \
    --deepep-mode normal \
    --deepep-dispatcher-output-dtype int8 \
    --dtype bfloat16 \
    --mem-fraction-static 0.83 \
    --chunked-prefill-size 40960 \
    --max-prefill-tokens 40960 \
    --max-running-requests 24 \
    --kv-cache-dtype fp8_e4m3 \
    --page-size 64 \
    --model-config-parser spark_v1 \
    --tokenizer-mode slow \
    --chat-template /ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/Spark-ChatTemplate_1024_infer.jinja \
    --attention-backend dsa \
    --prefill-attention-backend dsa \
    --decode-attention-backend dsa \
    --dsa-prefill-backend flashmla_sparse \
    --dsa-decode-backend flashmla_kv \
    --dsa-paged-mqa-logits-backend lightop \
    --dsa-topk-backend lightop \
    --sampling-backend pytorch \
    --moe-runner-backend deep_gemm \
    --quantization slimquant_marlin \
    --cuda-graph-backend-decode disabled \
    --cuda-graph-backend-prefill disabled \
    --disable-overlap-schedule \
    --speculative-algorithm DSPARK \
    --speculative-draft-model-path /ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/draft \
    --speculative-num-steps 1 \
    --speculative-eagle-topk 1 \
    --speculative-num-draft-tokens 9 \
    --speculative-dspark-block-size 8 \
    --speculative-draft-attention-backend triton \
    --speculative-draft-kv-cache-dtype fp8_e4m3 \
    --speculative-draft-model-quantization slimquant_marlin \
    --speculative-moe-runner-backend deep_gemm \
    --speculative-moe-a2a-backend deepep \
    --enable-request-time-stats-logging \
    --mooncake-enable-page-wise-load \
    --mooncake-enable-waiting-queue-dfs-prefetch \
    --mooncake-waiting-queue-dfs-prefetch-workers 4 \
    --mooncake-waiting-queue-dfs-prefetch-max-requests 12 \
    --enable-metrics \
    --enable-cache-report \
> log/p/p_20261206_033106.log 2>&1 &
