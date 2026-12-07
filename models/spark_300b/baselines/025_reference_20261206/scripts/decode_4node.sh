#!/usr/bin/env bash
# =============================================================================
# Decode：四节点 TP32 / DP16 / EP32，attention TP2，1M 上下文
# 保留 1110rc2 的模型、节点默认值、环境开关和引擎参数。
# 输入：$1=MODEL_PATH，$2=CHAT_TEMPLATE，$3=NNODES；未提供时使用环境变量/原默认值。
# LOCAL_IP / MASTER_IP 可由部署平台注入；兼容 P_IP、D0_IP... 和 NODE_RANK。
# 公共调优仍来自镜像 /root/env-dspark.sh
# =============================================================================
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
SGLANG_DEPLOY_ROLE=decode-1m

# ============================ 2. 节点 / 端口 ============================
export NODE_RANK="${NODE_RANK:-0}"
export NNODES="${3:-${NNODES:-4}}"
export P_IP="${P_IP:-12.6.14.30}"
export D0_IP="${D0_IP:-12.6.14.31}"
export D1_IP="${D1_IP:-12.6.14.32}"
export D2_IP="${D2_IP:-12.6.14.33}"
export D3_IP="${D3_IP:-12.6.14.34}"
case "${NODE_RANK}" in
  0) export LOCAL_IP="${LOCAL_IP:-${D0_IP}}" ;;
  1) export LOCAL_IP="${LOCAL_IP:-${D1_IP}}" ;;
  2) export LOCAL_IP="${LOCAL_IP:-${D2_IP}}" ;;
  3) export LOCAL_IP="${LOCAL_IP:-${D3_IP}}" ;;
  *) echo "[ERROR] decode-1m 的 NODE_RANK 只能为 0/1/2/3" >&2; exit 2 ;;
esac
export MASTER_IP="${MASTER_IP:-${D0_IP}}"
export PORT="${PORT:-30125}"
export DIST_PORT="${DIST_PORT:-5118}"
export BOOTSTRAP_PORT="${BOOTSTRAP_PORT:-8998}"
export DIST_INIT_ADDR="${DIST_INIT_ADDR:-${MASTER_IP}:${DIST_PORT}}"
[[ "${NNODES}" == "4" ]] || { echo "[ERROR] decode-1m 要求 NNODES=4，当前为 ${NNODES}" >&2; exit 2; }

# ============================ 3. 模型 / 模板 / 镜像路径 ============================
export MODEL_PATH="${1:-${MODEL_PATH:-/ai_data/models/300b_fast_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261029_packed}}"
export CHAT_TEMPLATE="${2:-${CHAT_TEMPLATE:-${MODEL_PATH}/Spark-ChatTemplate_1024_infer.jinja}}"
export DRAFT_MODEL_PATH="${DRAFT_MODEL_PATH:-${MODEL_PATH}/draft}"
readonly MODEL_PATH CHAT_TEMPLATE
export ROCSHMEM_TOPO_FILE_FORCE="${ROCSHMEM_TOPO_FILE_FORCE:-/root/topo.config}"
export MOONCAKE_MASTER_METRICS_PORT="${MOONCAKE_MASTER_METRICS_PORT:-9014}"

# ============================ 4. 日志 / 缓存目录 ============================
export RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"
export RUN_TS="${RUN_TS:-${RUN_ID}}"
export LOG_DIR="${LOG_DIR:-${SCRIPT_DIR}/log/d${NODE_RANK}}"
export SERVE_LOG="${SERVE_LOG:-${LOG_DIR}/decode_1m_d_rank${NODE_RANK}_${RUN_TS}.log}"
export TRITON_CACHE_DIR="${TRITON_CACHE_DIR:-/tmp/sglang-d-1m-triton/${RUN_ID}/rank${NODE_RANK}}"

# ============================ 5. 网络 / IB ============================
export NET_IFACE="${NET_IFACE:-ib0}"
export IB_DEVICES="${IB_DEVICES:-shca_0,shca_1,shca_2,shca_3}"
export NCCL_SOCKET_IFNAME="${NET_IFACE}"
export GLOO_SOCKET_IFNAME="${NET_IFACE}"
export NCCL_IB_HCA="${IB_DEVICES}"
export ROCSHMEM_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export MC_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export SGLANG_HOST_IP="${LOCAL_IP}"
export NO_PROXY="localhost,127.0.0.1,${P_IP},${D0_IP},${D1_IP},${D2_IP},${D3_IP}"
export no_proxy="${NO_PROXY}"

# ============================ 6. 引擎开关 / 角色固定区 ============================
# 以下沿用 1110rc2 的角色值；固定赋值会覆盖镜像公共层及外部同名变量。
# 保留本版 target boost=1、dispatch=32、共享堆=256 MiB 及内存审计开关。
export SGLANG_DSPARK_SWA_KV_POOL_TARGET_BOOST=1
export SGLANG_DSA_DECODE_LAZY_INDEX_K_WORKSPACE=1
export SGLANG_1M_MEMORY_AUDIT=1
export SGLANG_CUDA_CACHE_TRIM_ON_FREEZE_GC=1
export PYTHONDONTWRITEBYTECODE=1
export SGLANG_ALLOW_OVERWRITE_LONGER_CONTEXT_LEN=1
export SGLANG_PD_DECODE_SYNC_HIERARCHY=1
export SGLANG_SPARK_DSPARK_MASKED_KV_COMMIT=1
export SGLANG_DSPARK_LIGHTOP_MARKOV=1
export SGLANG_PERF_LM_HEAD_TP_SIZE=0
export SGLANG_EXPERIMENTAL_DSV4_DECODE_RADIX_CACHE=1
export SGLANG_DEEPGEMM_DECODE_W6=1
export SGLANG_DISABLE_DRAFT_EXTEND_CUDA_GRAPH=1
export SGLANG_DSPARK_FOLDED_PROPOSAL=0
export SGLANG_HCU_DSPARK_FAST_PREP=0
export SGLANG_SPARK_DSPARK_ATTENTION_TP2=1
export SGLANG_SPARK_DSPARK_TP8_TARGET_GRAPH=1
export SGLANG_DSA_HCU_USE_BF16_FLASH_MLA=1
export SGLANG_DEEPEP_NUM_MAX_DISPATCH_TOKENS_PER_RANK=32
export ROCSHMEM_HEAP_SIZE=268435456
export ROCSHMEM_GDA_NUM_QPS_DEFAULT_CTX=288
export DEEPEP_ENABLE_LL_LAYERED_OPT=1
export DEEPEP_LL_LAYERED_OPT_TOKEN_NUMS_THRESHOLD=0
export SGLANG_DP_SCHEDULER_SYNC_TRANSPORT=gloo
export SGLANG_ENABLE_ASYNC_DP_MLP_SYNC=0
export SGLANG_KV_LAYOUT_HCU_FA=0
export SGLANG_DSA_STRIDED_RMS_INPUT=1
export SGLANG_DSA_FUSED_RMS_CLAMP_OUTPUT=1
export SGLANG_DSA_HCU_TARGET_VERIFY_GROUPED_MQA=1
export SGLANG_DSA_HCU_PAGED_TOPK_COMPACT=1
export SGLANG_DSA_HCU_LONG_PAGED_MQA_TOPK_SAMPLE=1
export SGLANG_DSA_HCU_FUSE_INDEXER_K_ROPE=1
export SGLANG_DSA_HCU_FUSE_MLA_CLAMP_SMOOTH=1
export SGLANG_DSA_HCU_D_MLA_PACKED_RESCALE=0
export SGLANG_SPARK_W4A8_LL_COMBINED_PHASES=0
export SGLANG_HCU_DSPARK_SWA_RING_GPU_REFRESH=0
export LIGHTOP_W8A8_SMALL_M_ASM=0

# ============================ 7. Mooncake / PD 传输 ============================
export MOONCAKE_LOCAL_HOSTNAME="${LOCAL_IP}"
export MOONCAKE_MASTER="${MOONCAKE_MASTER:-${D0_IP}:50156}"
export MOONCAKE_TE_META_DATA_SERVER="${MOONCAKE_TE_META_DATA_SERVER:-http://${D0_IP}:8095/metadata}"
export MOONCAKE_PROTOCOL="${MOONCAKE_PROTOCOL:-rdma}"
export MOONCAKE_GLOBAL_SEGMENT_SIZE="${MOONCAKE_GLOBAL_SEGMENT_SIZE:-0gb}"
export MOONCAKE_DEVICE="${IB_DEVICES}"

# ============================ 8. 显式清理 ============================
# 本角色保留原行为，不新增 unset。

# ============================ 9. 启动参数 ============================
# 参数顺序及容量值沿用原脚本，改为数组以保持每个参数的边界。
SERVER_ARGS=(
  # ---- P/D 分离 / 传输 / 回退 ----
  --disaggregation-mode decode
  --disaggregation-decode-enable-radix-cache
  --disaggregation-transfer-backend mooncake
  --disaggregation-bootstrap-port "${BOOTSTRAP_PORT}"
  --disaggregation-ib-device "${IB_DEVICES}"
  --disaggregation-decode-retraction-rebootstrap
  --disaggregation-decode-retraction-backup cpu_tensor
  --allow-auto-truncate

  # ---- 负载均衡 / 请求池 ----
  --load-balance-method total_tokens
  --num-reserved-decode-tokens 4096

  # ---- 模型 / 服务监听 / 分布式初始化 ----
  --model-path "${MODEL_PATH}"
  --trust-remote-code
  --served-model-name spark
  --host "${LOCAL_IP}"
  --port "${PORT}"
  --dist-init-addr "${DIST_INIT_ADDR}"
  --nnodes "${NNODES}"
  --node-rank "${NODE_RANK}"

  # ---- 并行拓扑：TP32 / DP16 / EP32（attention TP2） ----
  --tp-size 32
  --dp-size 16
  --enable-dp-attention
  --enable-dp-lm-head
  --enable-dp-attention-local-control-broadcast
  --ep-size 32
  --moe-dense-tp-size 32

  # ---- MoE / 通信 ----
  --moe-a2a-backend deepep
  --deepep-mode low_latency
  --deepep-dispatcher-output-dtype int8

  # ---- 上下文 / 显存 / KV / 请求容量 ----
  --dtype bfloat16
  --mem-fraction-static 0.94
  --chunked-prefill-size 1024
  --max-prefill-tokens 1024
  --max-running-requests 16
  --context-length 1048576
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
  --dsa-prefill-backend flashmla_kv
  --dsa-decode-backend flashmla_kv
  --dsa-paged-mqa-logits-backend lightop
  --dsa-topk-backend lightop
  --sampling-backend pytorch

  # ---- MoE runner / 量化 ----
  --moe-runner-backend deep_gemm
  --quantization slimquant_marlin

  # ---- 通信 / CUDA Graph（decode breakable，bs 2） ----
  --disable-custom-all-reduce
  --cuda-graph-backend-decode breakable
  --cuda-graph-max-bs-decode 2
  --cuda-graph-bs-decode 2
  --cuda-graph-backend-prefill disabled

  # ---- DSPARK 投机解码 ----
  --speculative-algorithm DSPARK
  --speculative-draft-model-path "${DRAFT_MODEL_PATH}"
  --speculative-num-steps 1
  --speculative-eagle-topk 1
  --speculative-num-draft-tokens 9
  --speculative-dspark-block-size 8
  --speculative-draft-attention-backend triton
  --speculative-draft-kv-cache-dtype fp8_e4m3
  --speculative-draft-model-quantization slimquant_marlin
  --speculative-moe-runner-backend deep_gemm
  --speculative-moe-a2a-backend deepep

  # ---- 总 token 池 / 调度 ----
  # --max-total-tokens 1056768 可选
  --disable-overlap-schedule

  # ---- 指标 ----
  --enable-metrics
)

# ============================ 10. 日志准备 / 启动 ============================
mkdir -p "${LOG_DIR}" "${TRITON_CACHE_DIR}"
# exec 保留模型进程的退出状态，并让服务直接接收容器信号。
exec > >(tee -a "${SERVE_LOG}") 2>&1
echo "[INFO] role=${SGLANG_DEPLOY_ROLE} rank=${NODE_RANK}/${NNODES} local_ip=${LOCAL_IP} log=${SERVE_LOG}"
echo "[INFO] DeepEP dispatch=${SGLANG_DEEPEP_NUM_MAX_DISPATCH_TOKENS_PER_RANK} ROCSHMEM_HEAP_SIZE=${ROCSHMEM_HEAP_SIZE}"
exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"

