#!/usr/bin/env bash
# =============================================================================
# Prefill：单节点 TP8 / CP8 / EP8，1M 上下文
# 保留 1110rc2 的模型、节点默认值、环境开关和引擎参数。
# 输入：$1=MODEL_PATH，$2=CHAT_TEMPLATE，$3=NNODES；未提供时使用环境变量/原默认值。
# LOCAL_IP / MASTER_IP 可由部署平台注入；兼容 P_IP、D0_IP... 和 NODE_RANK。
# 公共调优仍来自镜像 /root/env-dspark.sh
# =============================================================================
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
SGLANG_DEPLOY_ROLE=prefill

# ============================ 2. 节点 / 端口 ============================
export NODE_RANK="${NODE_RANK:-0}"
export NNODES="${3:-${NNODES:-1}}"
export LOCAL_IP="${LOCAL_IP:-${P_IP:-12.6.14.30}}"
export P_IP="${LOCAL_IP}"
export MASTER_IP="${MASTER_IP:-${LOCAL_IP}}"
export PORT="${PORT:-30123}"
export DIST_PORT="${DIST_PORT:-5118}"
[[ "${NODE_RANK}" == "0" ]] || { echo "[ERROR] P 的 NODE_RANK 只能为 0" >&2; exit 2; }
export BOOTSTRAP_PORT="${BOOTSTRAP_PORT:-8998}"
export DIST_INIT_ADDR="${DIST_INIT_ADDR:-${MASTER_IP}:${DIST_PORT}}"
[[ "${NNODES}" == "1" ]] || { echo "[ERROR] prefill 要求 NNODES=1，当前为 ${NNODES}" >&2; exit 2; }

# ============================ 3. 模型 / 模板 / 镜像路径 ============================
export MODEL_PATH="${1:-${MODEL_PATH:-/model/300b_1024_ep3_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261021}}"
export CHAT_TEMPLATE="${2:-${CHAT_TEMPLATE:-${MODEL_PATH}/Spark-ChatTemplate_1024_infer.jinja}}"
export DRAFT_MODEL_PATH="${DRAFT_MODEL_PATH:-${MODEL_PATH}/draft}"
readonly MODEL_PATH CHAT_TEMPLATE
export ROCSHMEM_TOPO_FILE_FORCE="${ROCSHMEM_TOPO_FILE_FORCE:-/root/topo.config}"
export MOONCAKE_MASTER_METRICS_PORT=9014

# ============================ 4. 日志 / 缓存目录 ============================
export RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"
export LOG_DIR="${LOG_DIR:-${SCRIPT_DIR}/log/p}"
export LOG_FILE="${LOG_FILE:-${LOG_DIR}/p_${RUN_ID}.log}"
export PYTHONPYCACHEPREFIX="${PYTHONPYCACHEPREFIX:-/tmp/spark-delivery-pycache/${RUN_ID}/${HOSTNAME}}"
export TRITON_CACHE_DIR="${TRITON_CACHE_DIR:-/tmp/sglang-p-triton/${RUN_ID}}"

# ============================ 5. 网络 / IB ============================
export NET_IFACE="${NET_IFACE:-ib0}"
export IB_DEVICES="${IB_DEVICES:-shca_0,shca_1,shca_2,shca_3}"
export NCCL_SOCKET_IFNAME="${NET_IFACE}"
export GLOO_SOCKET_IFNAME="${NET_IFACE}"
export NCCL_IB_HCA="${IB_DEVICES}"
export ROCSHMEM_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export MC_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export SGLANG_HOST_IP="${LOCAL_IP}"
export NO_PROXY=localhost,127.0.0.1,${P_IP}
export no_proxy=${NO_PROXY}

# ============================ 6. 引擎开关 / 角色固定区 ============================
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
export SGLANG_DSA_MQA_LOGITS_FREE_MEM_FRACTION=0.1 # 限制mqa logits申请显存
export SGLANG_KV_LAYOUT_HCU_FA=0
export PYTORCH_ALLOC_CONF=expandable_segments:True
export SGLANG_RC2_P_BROADCAST_MEMORYVIEW=1
export SGLANG_RC2_P_CONTROL_TENSOR_REUSE=1
export SGLANG_RC2_P_IDLE_HEAP_TRIM=1
# 可选：L3 每个 key 对应的token数
export SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE=128

# ============================ 7. Mooncake / PD 传输 ============================
export MOONCAKE_MASTER="${MOONCAKE_MASTER:-12.6.14.31:50156}"
export MOONCAKE_TE_META_DATA_SERVER="${MOONCAKE_TE_META_DATA_SERVER:-http://12.6.14.31:8095/metadata}"
export MOONCAKE_CHECK_SERVER=true
export MOONCAKE_STANDALONE_STORAGE=false
export MOONCAKE_TENANT_ID=spark_main_w4a8_dspark_w8a8_20261021
export MOONCAKE_LOCAL_HOSTNAME=${P_IP}
export MOONCAKE_PROTOCOL=rdma
export MOONCAKE_DEVICE=${IB_DEVICES}
export MOONCAKE_GLOBAL_SEGMENT_SIZE=0gb

# ============================ 8. 显式清理 ============================
unset SGLANG_HICACHE_MOONCAKE_CONFIG_PATH
unset LIGHTOP_W8A8_TUNING_FILE

# ============================ 9. 启动参数 ============================
# 参数顺序及容量值沿用原脚本，改为数组以保持每个参数的边界。
# ==================== L4/DFS专属参数 ====================
export MOONCAKE_ENABLE_DFS=1
export MOONCAKE_DFS_FS_ADAPTER=posix
export MOONCAKE_DFS_ROOT_DIR=__DFS_CACHE_ROOT__
export MOONCAKE_DFS_ALLOCATOR_TYPE=bucket
export MOONCAKE_DFS_BUCKET_CAPACITY=4294967296
export MOONCAKE_ENABLE_SSD_OFFLOAD=1
export MOONCAKE_OFFLOAD_STORAGE_BACKEND_DESCRIPTOR=distributed_storage_backend
export MOONCAKE_OFFLOAD_FILE_STORAGE_PATH=__DFS_CACHE_ROOT__
export MOONCAKE_DFS_BATCH_READ_THREADS=32
export SGLANG_UVICORN_WORKER_HEALTHCHECK_TIMEOUT=60
export MOONCAKE_DFS_FORCE_ONE_REPLICA=True
export MOONCAKE_DFS_BATCH_READ_MERGE_ENABLED=1
export MC_STORE_MEMCPY=1
export MOONCAKE_OFFLOAD_LOCAL_BUFFER_SIZE_BYTES=1048576
export SGLANG_TIMEOUT_KEEP_ALIVE=75
export SGLANG_MOONCAKE_SESSION_REFRESH_AGE_S=5
export SGLANG_MOONCAKE_LOCAL_BUFFER_SIZE=1073741824
export MC_DISABLE_HIP=1
export MC_STORE_DFS_READ_TRACE=1
export SGLANG_MOONCAKE_ENABLE_PREFETCH_BATCHING=1
# ==================== L4/DFS环境结束 ====================
SERVER_ARGS=(
  # ---- P/D 分离 / 传输 / 缓存层拆分 ----
  --disaggregation-mode prefill
  --disaggregation-transfer-backend mooncake
  --enable-dsa-cache-layer-split
  --enable-unified-cache-external-linker
  --disaggregation-bootstrap-port "${BOOTSTRAP_PORT}"
  --disaggregation-ib-device "${IB_DEVICES}"

  # ---- 模型 / 上下文 / 服务监听 ----
  --model-path "${MODEL_PATH}"
  --allow-auto-truncate
  --context-length 1048576
  --trust-remote-code
  --served-model-name spark
  --host "${LOCAL_IP}"
  --port "${PORT}"

  # ---- 并行拓扑：TP8 / CP8 / EP8 ----
  --tp-size 8
  --attn-cp-size 8
  --enable-prefill-cp
  --cp-strategy interleave
  --ep-size 8

  # ---- MoE / 通信 ----
  --moe-a2a-backend megamoe
  --deepep-mode normal
  --deepep-dispatcher-output-dtype int8

  # ---- 上下文 / 显存 / KV / 请求容量 ----
  --dtype bfloat16
  --mem-fraction-static 0.83
  --chunked-prefill-size 40960
  --max-prefill-tokens 40960
  # 1m场景下推荐改为1
  --max-running-requests 4
  --kv-cache-dtype fp8_e4m3
  --page-size 64

  # ---- 模型解析器 / Tokenizer / Chat 模板 ----
  --model-config-parser spark_v1
  --tokenizer-mode slow
  --chat-template "${CHAT_TEMPLATE}"

  # ---- Attention（DSA）/ 采样后端 ----
  --attention-backend dsa
  --prefill-attention-backend dsa
  --decode-attention-backend dsa
  --dsa-prefill-backend flashmla_sparse
  --dsa-decode-backend flashmla_kv
  --dsa-paged-mqa-logits-backend lightop
  --dsa-topk-backend lightop
  --sampling-backend pytorch

  # ---- MoE runner / 量化 ----
  --moe-runner-backend deep_gemm
  --quantization slimquant_marlin

  # ---- CUDA Graph / 调度（P 侧图关闭） ----
  --cuda-graph-backend-decode disabled
  --cuda-graph-backend-prefill disabled
  --disable-overlap-schedule

  # ---- DSPARK 投机解码 ----
  --speculative-algorithm DSPARK
  --speculative-draft-model-path "${DRAFT_MODEL_PATH:-${MODEL_PATH}/draft}"
  --speculative-num-steps 1
  --speculative-eagle-topk 1
  --speculative-num-draft-tokens 9
  --speculative-dspark-block-size 8
  --speculative-draft-attention-backend triton
  --speculative-draft-kv-cache-dtype fp8_e4m3
  --speculative-draft-model-quantization slimquant_marlin
  --speculative-moe-runner-backend deep_gemm
  --speculative-moe-a2a-backend deepep

  # ---- 指标 ----
  --enable-metrics
  # L4/DFS CLI
  --mooncake-enable-page-wise-load
  --mooncake-enable-waiting-queue-dfs-prefetch
  --mooncake-waiting-queue-dfs-prefetch-workers=4
  --mooncake-waiting-queue-dfs-prefetch-max-requests=12
)

# ============================ 10. 日志准备 / 启动 ============================
mkdir -p "${LOG_DIR}" "${TRITON_CACHE_DIR}"
# exec 保留模型进程的退出状态，并让服务直接接收容器信号。
exec > >(tee -a "${LOG_FILE}") 2>&1
echo "[INFO] role=${SGLANG_DEPLOY_ROLE} rank=${NODE_RANK}/${NNODES} local_ip=${LOCAL_IP} log=${LOG_FILE}"
exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"

