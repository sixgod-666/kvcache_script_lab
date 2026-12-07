export NODE_RANK=0
export LOCAL_IP=10.113.129.25
export SGLANG_DEPLOY_ROLE=decode
export NNODES=2
export D0_IP=10.113.129.25
export D1_IP=10.113.129.26
export MASTER_IP=10.113.129.25
export PORT="${PORT:-30125}"
export DIST_PORT="${DIST_PORT:-5118}"
export BOOTSTRAP_PORT="${BOOTSTRAP_PORT:-8998}"
export DIST_INIT_ADDR=10.113.129.25:5118
export MODEL_PATH=/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed
export CHAT_TEMPLATE=/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/Spark-ChatTemplate_1024_infer.jinja
export DRAFT_MODEL_PATH=/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/draft
export ROCSHMEM_TOPO_FILE_FORCE="${ROCSHMEM_TOPO_FILE_FORCE:-/root/topo.config}"
export MOONCAKE_MASTER_METRICS_PORT="${MOONCAKE_MASTER_METRICS_PORT:-9014}"
export NET_IFACE="${NET_IFACE:-ib0}"
export IB_DEVICES="${IB_DEVICES:-shca_0,shca_1,shca_2,shca_3}"
export NCCL_SOCKET_IFNAME="${NET_IFACE}"
export GLOO_SOCKET_IFNAME="${NET_IFACE}"
export NCCL_IB_HCA="${IB_DEVICES}"
export ROCSHMEM_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export MC_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export NO_PROXY=localhost,127.0.0.1,10.113.129.25,10.113.129.26
export SGLANG_DSPARK_SWA_KV_POOL_TARGET_BOOST=0
export SGLANG_HCU_DSPARK_FAST_PREP=1
export SGLANG_SPARK_LIGHTOP_PREPROCESS=1
export HIP_GRAPH_ACCUMULATE_DISPATCH=1
export SGLANG_SPARK_DSPARK_FLASHMLA=1
export SGLANG_PD_DECODE_SYNC_HIERARCHY=1
export SGLANG_SPARK_DSPARK_MASKED_KV_COMMIT=1
export SGLANG_DSPARK_LIGHTOP_MARKOV=1
export SGLANG_PERF_LM_HEAD_TP_SIZE=8
export SGLANG_EXPERIMENTAL_DSV4_DECODE_RADIX_CACHE=1
export PYTHONDONTWRITEBYTECODE=1
export SGLANG_DEEPGEMM_DECODE_W6=1
export ROCSHMEM_HEAP_SIZE=1073741824
export SGLANG_DEEPEP_NUM_MAX_DISPATCH_TOKENS_PER_RANK=128
export SGLANG_DSA_HCU_USE_BF16_FLASH_MLA=1
export ROCSHMEM_GDA_NUM_QPS_DEFAULT_CTX=288
export DEEPEP_ENABLE_LL_LAYERED_OPT=1
export DEEPEP_LL_LAYERED_OPT_TOKEN_NUMS_THRESHOLD=0
export SGLANG_DP_SCHEDULER_SYNC_TRANSPORT=gloo
export SGLANG_ENABLE_ASYNC_DP_MLP_SYNC=0
export SGLANG_DISABLE_DRAFT_EXTEND_CUDA_GRAPH=0
export GLIBC_TUNABLES="${GLIBC_TUNABLES:-glibc.rtld.optional_static_tls=0x4000}"
export GPU_MAX_HW_QUEUES="${GPU_MAX_HW_QUEUES:-4}"
export HSA_FORCE_FINE_GRAIN_PCIE="${HSA_FORCE_FINE_GRAIN_PCIE:-1}"
export HSA_KERNARG_POOL_SIZE="${HSA_KERNARG_POOL_SIZE:-8388608}"
export HSA_USE_SVM="${HSA_USE_SVM:-0}"
export MC_ENABLE_DEST_DEVICE_AFFINITY="${MC_ENABLE_DEST_DEVICE_AFFINITY:-1}"
export MC_IB_GID_INDEX="${MC_IB_GID_INDEX:-0}"
export MC_IB_PCI_RELAXED_ORDERING="${MC_IB_PCI_RELAXED_ORDERING:-0}"
export NCCL_DEBUG="${NCCL_DEBUG:-INFO}"
export NCCL_NET_PLUGIN="${NCCL_NET_PLUGIN:-shca}"
export NCCL_PLUGIN_P2P="${NCCL_PLUGIN_P2P:-ib}"
export PYTHONFAULTHANDLER="${PYTHONFAULTHANDLER:-1}"
export PYTHONUNBUFFERED="${PYTHONUNBUFFERED:-1}"
export ROC_AQL_QUEUE_SIZE="${ROC_AQL_QUEUE_SIZE:-131072}"
export ROCSHMEM_DISABLE_HDP_FLUSH="${ROCSHMEM_DISABLE_HDP_FLUSH:-1}"
export ROCSHMEM_IB_GID_INDEX="${ROCSHMEM_IB_GID_INDEX:-0}"
export ROCSHMEM_MAX_NUM_CONTEXTS="${ROCSHMEM_MAX_NUM_CONTEXTS:-1}"
export SGLANG_DISABLE_DSA_INDEXER_FUSION="${SGLANG_DISABLE_DSA_INDEXER_FUSION:-1}"
export SGLANG_DISABLE_TRITON_SYMM_MEM_AG="${SGLANG_DISABLE_TRITON_SYMM_MEM_AG:-1}"
export SGLANG_DISAGGREGATION_BOOTSTRAP_TIMEOUT="${SGLANG_DISAGGREGATION_BOOTSTRAP_TIMEOUT:-10000}"
export SGLANG_DISAGGREGATION_WAITING_TIMEOUT="${SGLANG_DISAGGREGATION_WAITING_TIMEOUT:-10000}"
export SGLANG_DSA_COMPACT_INDEX_K_CACHE_PD="${SGLANG_DSA_COMPACT_INDEX_K_CACHE_PD:-1}"
export SGLANG_DSA_FUSE_TOPK="${SGLANG_DSA_FUSE_TOPK:-true}"
export SGLANG_DSA_HCU_FUSE_LN_ROPE="${SGLANG_DSA_HCU_FUSE_LN_ROPE:-0}"
export SGLANG_DSA_HCU_INT8_INDEX_K_CACHE="${SGLANG_DSA_HCU_INT8_INDEX_K_CACHE:-1}"
export SGLANG_DSA_HCU_LIGHTOP_INT8_INDEX_K_DEQUANT="${SGLANG_DSA_HCU_LIGHTOP_INT8_INDEX_K_DEQUANT:-1}"
export SGLANG_DSA_HCU_LIGHTOP_MASK_TOPK="${SGLANG_DSA_HCU_LIGHTOP_MASK_TOPK:-0}"
export SGLANG_DSA_TRITON_PREFILL="${SGLANG_DSA_TRITON_PREFILL:-false}"
export SGLANG_ENABLE_HEALTH_ENDPOINT_GENERATION="${SGLANG_ENABLE_HEALTH_ENDPOINT_GENERATION:-0}"
export SGLANG_ENABLE_JIT_DEEPGEMM="${SGLANG_ENABLE_JIT_DEEPGEMM:-0}"
export SGLANG_GROUPGEMM="${SGLANG_GROUPGEMM:-true}"
export SGLANG_HCU_FP8_KV_DEQUANT_BF16="${SGLANG_HCU_FP8_KV_DEQUANT_BF16:-0}"
export SGLANG_HEALTH_CHECK_TIMEOUT="${SGLANG_HEALTH_CHECK_TIMEOUT:-10000}"
export SGLANG_JIT_DEEPGEMM_PRECOMPILE="${SGLANG_JIT_DEEPGEMM_PRECOMPILE:-0}"
export SGLANG_OPT_USE_TOPK_V2="${SGLANG_OPT_USE_TOPK_V2:-1}"
export SGLANG_PLUGINS="${SGLANG_PLUGINS:-tokenflow}"
export SGLANG_ROCM_USE_AITER_MOE="${SGLANG_ROCM_USE_AITER_MOE:-0}"
export SGLANG_TOKENFLOW_LEGACY_COMPAT="${SGLANG_TOKENFLOW_LEGACY_COMPAT:-1}"
export SGLANG_USE_AITER="${SGLANG_USE_AITER:-0}"
export SGLANG_USE_AITER_AG="${SGLANG_USE_AITER_AG:-0}"
export SGLANG_USE_AITER_AR="${SGLANG_USE_AITER_AR:-0}"
export SGLANG_USE_AITER_MOE="${SGLANG_USE_AITER_MOE:-0}"
export SGLANG_USE_DEEPGEMM_BMM="${SGLANG_USE_DEEPGEMM_BMM:-0}"
export SGLANG_USE_LIGHTOP="${SGLANG_USE_LIGHTOP:-1}"
export SGLANG_USE_LIGHTOP_BACKAND="${SGLANG_USE_LIGHTOP_BACKAND:-0}"
export SGLANG_USE_LIGHTOP_EP_GATHER="${SGLANG_USE_LIGHTOP_EP_GATHER:-0}"
export SGLANG_USE_LIGHTOP_EP_MOE_ALIGN="${SGLANG_USE_LIGHTOP_EP_MOE_ALIGN:-0}"
export SGLANG_USE_LIGHTOP_EP_SCATTER="${SGLANG_USE_LIGHTOP_EP_SCATTER:-0}"
export SGLANG_USE_LIGHTOP_MASK_TOPK="${SGLANG_USE_LIGHTOP_MASK_TOPK:-0}"
export SGLANG_USE_LIGHTOP_PREFILL_DEQUANT="${SGLANG_USE_LIGHTOP_PREFILL_DEQUANT:-0}"
export SPARK_V1_RAW_SENTENCEPIECE="${SPARK_V1_RAW_SENTENCEPIECE:-1}"
export TORCHDYNAMO_DISABLE="${TORCHDYNAMO_DISABLE:-1}"
export USE_DCU_CUSTOM_ALLREDUCE="${USE_DCU_CUSTOM_ALLREDUCE:-0}"
export W8A8_SUPPORT_METHODS="${W8A8_SUPPORT_METHODS:-3}"
export SGLANG_RAGGED_VERIFY_MODE="${SGLANG_RAGGED_VERIFY_MODE:-static}"
export SGLANG_USE_LIGHTOP_FUSE_GELU_CLAMP_SMOOTH_QUANT="${SGLANG_USE_LIGHTOP_FUSE_GELU_CLAMP_SMOOTH_QUANT:-1}"
export SGLANG_SPARK_W4A8_CT="${SGLANG_SPARK_W4A8_CT:-1}"
export SGLANG_USE_W4A8_CONTIGUOUS_HIPC="${SGLANG_USE_W4A8_CONTIGUOUS_HIPC:-1}"
export SGLANG_USE_W4A8_MASKED_HIPC="${SGLANG_USE_W4A8_MASKED_HIPC:-1}"
export SGLANG_USE_LIGHTOP_W4A8_MARLIN_MOE="${SGLANG_USE_LIGHTOP_W4A8_MARLIN_MOE:-0}"
export SGLANG_USE_LIGHTOP_MOE_GATE="${SGLANG_USE_LIGHTOP_MOE_GATE:-1}"
export SGLANG_USE_LIGHTOP_FUSE_DEEPEP_PREP="${SGLANG_USE_LIGHTOP_FUSE_DEEPEP_PREP:-1}"
export SGLANG_USE_LIGHTOP_FUSE_SMOOTH_PER_TOKEN_QUANT="${SGLANG_USE_LIGHTOP_FUSE_SMOOTH_PER_TOKEN_QUANT:-1}"
export SGLANG_USE_LIGHTOP_FUSE_DENSE_GELU_CLAMP_SMOOTH_QUANT="${SGLANG_USE_LIGHTOP_FUSE_DENSE_GELU_CLAMP_SMOOTH_QUANT:-1}"
export SGLANG_USE_LIGHTOP_RMSNORM_CLAMP="${SGLANG_USE_LIGHTOP_RMSNORM_CLAMP:-1}"
export SGLANG_USE_LIGHTOP_FUSE_Q_A_RMSNORM_CLAMP_SMOOTH_QUANT="${SGLANG_USE_LIGHTOP_FUSE_Q_A_RMSNORM_CLAMP_SMOOTH_QUANT:-1}"
export SGLANG_USE_LIGHTOP_FUSE_DECODER_RMSNORM_CLAMP_SMOOTH_QUANT="${SGLANG_USE_LIGHTOP_FUSE_DECODER_RMSNORM_CLAMP_SMOOTH_QUANT:-1}"
export SGLANG_DSPARK_SWA_KV_POOL="${SGLANG_DSPARK_SWA_KV_POOL:-1}"
export SGLANG_DSPARK_PD_SKIP_SWA_DRAFT_KV="${SGLANG_DSPARK_PD_SKIP_SWA_DRAFT_KV:-1}"
export RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"
export RUN_TS="${RUN_TS:-${RUN_ID}}"
export LOG_DIR="log/d${NODE_RANK}"
export SERVE_LOG="${LOG_DIR}/service_${RUN_ID}.log"
export TRITON_CACHE_DIR="${TRITON_CACHE_DIR:-/tmp/sglang-d-triton/${RUN_ID}/rank${NODE_RANK}}"
export SGLANG_HOST_IP=10.113.129.25
export no_proxy="${NO_PROXY}"
export SGLANG_SPARK_W4A8_LL_COMBINED_PHASES=0
export SGLANG_HCU_DSPARK_SWA_RING_GPU_REFRESH=1
export SGLANG_DSA_HCU_D_MLA_PACKED_RESCALE=0
export SGLANG_DSA_STRIDED_RMS_INPUT=1
export SGLANG_DSA_FUSED_RMS_CLAMP_OUTPUT=1
export LIGHTOP_W8A8_SMALL_M_ASM=0
export SGLANG_DSA_HCU_TARGET_VERIFY_GROUPED_MQA=1
export SGLANG_DSA_HCU_PAGED_TOPK_COMPACT=1
export SGLANG_DSA_HCU_FUSE_INDEXER_K_ROPE=1
export SGLANG_DSA_HCU_FUSE_MLA_CLAMP_SMOOTH=1
mkdir -p -- "${LOG_DIR}" "${TRITON_CACHE_DIR}"
mkdir -p -- log/d0
nohup python3 -m sglang.launch_server \
    --disaggregation-mode decode \
    --disaggregation-decode-enable-radix-cache \
    --disaggregation-transfer-backend mooncake \
    --disaggregation-bootstrap-port 8998 \
    --disaggregation-ib-device shca_0,shca_1,shca_2,shca_3 \
    --disaggregation-decode-retraction-rebootstrap \
    --disaggregation-decode-retraction-backup cpu_tensor \
    --allow-auto-truncate \
    --load-balance-method total_tokens \
    --num-reserved-decode-tokens 4096 \
    --model-path /ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed \
    --trust-remote-code \
    --served-model-name spark \
    --host 10.113.129.25 \
    --port 30125 \
    --dist-init-addr 10.113.129.25:5118 \
    --nnodes 2 \
    --node-rank 0 \
    --tp-size 16 \
    --dp-size 16 \
    --enable-dp-attention \
    --enable-dp-lm-head \
    --enable-dp-attention-local-control-broadcast \
    --ep-size 16 \
    --moe-dense-tp-size 1 \
    --moe-a2a-backend deepep \
    --deepep-mode low_latency \
    --deepep-dispatcher-output-dtype int8 \
    --dtype bfloat16 \
    --mem-fraction-static 0.85 \
    --chunked-prefill-size 1024 \
    --max-prefill-tokens 1024 \
    --max-running-requests 32 \
    --context-length 1048576 \
    --kv-cache-dtype fp8_e4m3 \
    --page-size 64 \
    --model-config-parser spark_v1 \
    --tokenizer-mode slow \
    --chat-template /ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed/Spark-ChatTemplate_1024_infer.jinja \
    --attention-backend dsa \
    --prefill-attention-backend dsa \
    --decode-attention-backend dsa \
    --dsa-prefill-backend flashmla_kv \
    --dsa-decode-backend flashmla_kv \
    --dsa-paged-mqa-logits-backend lightop \
    --dsa-topk-backend lightop \
    --sampling-backend pytorch \
    --moe-runner-backend deep_gemm \
    --quantization slimquant_marlin \
    --disable-custom-all-reduce \
    --cuda-graph-backend-decode breakable \
    --cuda-graph-max-bs-decode 8 \
    --cuda-graph-bs-decode 1 2 3 4 5 6 7 8 \
    --cuda-graph-backend-prefill disabled \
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
    --enable-metrics \
    --enable-cache-report \
> log/d0/d_20261206_012109.log 2>&1 &
