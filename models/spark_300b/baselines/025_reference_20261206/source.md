# spark300B模型最佳实践（cookbook）

# 20261121

## 300b\_1024\_ep3\_main\_w4a8\_flexsmooth\_ssz\_dspark\_w8a8\_ssz\_20261021

### 1121镜像方案：

#### Master:

```Bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

export NODE_IP="${NODE_IP:-12.6.14.31}"
export MASTER_BIND_HOST="${MASTER_BIND_HOST:-$NODE_IP}"
export MASTER_PORT="${MASTER_PORT:-50156}"
export MASTER_METRICS_PORT="${MASTER_METRICS_PORT:-9014}"
export METADATA_BIND_HOST="${METADATA_BIND_HOST:-$NODE_IP}"
export METADATA_PORT="${METADATA_PORT:-8095}"
export CLIENT_TTL="${CLIENT_TTL:-60}"
export RUN_TS="${RUN_TS:-$(date +%Y%m%d_%H%M%S)}"

mkdir -p "$LOG_DIR"

command -v mooncake_master >/dev/null 2>&1 || {
  echo "mooncake_master was not found in PATH" >&2
  exit 1
}

exec mooncake_master \
  --rpc_address="$MASTER_BIND_HOST" \
  --rpc_port="$MASTER_PORT" \
  --metrics_port="$MASTER_METRICS_PORT" \
  --enable_http_metadata_server=true \
  --http_metadata_server_host="$METADATA_BIND_HOST" \
  --http_metadata_server_port="$METADATA_PORT" \
  --enable_metadata_cleanup_on_timeout=true \
  --client_ttl="$CLIENT_TTL" \
  --logtostderr=true \
  --minloglevel=0 \
  2>&1 | tee "${LOG_DIR}/master_${RUN_TS}.log"

```

#### Store:

```Bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

export NODE_IP="${NODE_IP:-12.6.14.32}"
export MASTER_HOST="${MASTER_HOST:-12.6.14.31}"
export MASTER_PORT="${MASTER_PORT:-50156}"
export METADATA_PORT="${METADATA_PORT:-8095}"

export STORE_BIND_HOST="${STORE_BIND_HOST:-$NODE_IP}"
export STORE_PORT="${STORE_PORT:-50052}"
export STORE_HTTP_PORT="${STORE_HTTP_PORT:-9300}"
export STORE_GLOBAL_SEGMENT_SIZE="${STORE_GLOBAL_SEGMENT_SIZE:-256gb}" # 容量大小,根据节点实际容量大小设置
export MOONCAKE_PROTOCOL="${MOONCAKE_PROTOCOL:-rdma}"
export RDMA_DEVICES="${RDMA_DEVICES:-shca_0,shca_1,shca_2,shca_3}"
export MC_ALLOWED_IBV_DEVICES="${MC_ALLOWED_IBV_DEVICES:-$RDMA_DEVICES}"
export MC_ENABLE_DEST_DEVICE_AFFINITY="${MC_ENABLE_DEST_DEVICE_AFFINITY:-1}"
export MC_IB_GID_INDEX="${MC_IB_GID_INDEX:-0}"
export MC_IB_PCI_RELAXED_ORDERING="${MC_IB_PCI_RELAXED_ORDERING:-0}"
export RUN_TS="${RUN_TS:-$(date +%Y%m%d_%H%M%S)}"
export MC_CUSTOM_TOPO_JSON=/root/topo-custom.json
export MC_MS_AUTO_DISC=1

mkdir -p "$LOG_DIR"

command -v mooncake_client >/dev/null 2>&1 || {
  echo "mooncake_client was not found in PATH" >&2
  exit 1
}

exec env -u MC_FORCE_TCP -u LD_PRELOAD mooncake_client \
  --host="$STORE_BIND_HOST" \
  --port="$STORE_PORT" \
  --master_server_address="$MASTER_HOST:$MASTER_PORT" \
  --metadata_server="http://$MASTER_HOST:$METADATA_PORT/metadata" \
  --protocol="$MOONCAKE_PROTOCOL" \
  --device_names="$RDMA_DEVICES" \
  --global_segment_size="$STORE_GLOBAL_SEGMENT_SIZE" \
  --enable_http_server=true \
  --http_port="$STORE_HTTP_PORT" \
  2>&1 | tee "${LOG_DIR}/store_${NODE_IP}_${RUN_TS}.log"

```



#### P:CP8EP8\-Dspark

```Bash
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
export MOONCAKE_MASTER_METRICS_PORT="${MOONCAKE_MASTER_METRICS_PORT:-9014}"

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
export SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE=64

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
)

# ============================ 10. 日志准备 / 启动 ============================
mkdir -p "${LOG_DIR}" "${TRITON_CACHE_DIR}"
# exec 保留模型进程的退出状态，并让服务直接接收容器信号。
exec > >(tee -a "${LOG_FILE}") 2>&1
echo "[INFO] role=${SGLANG_DEPLOY_ROLE} rank=${NODE_RANK}/${NNODES} local_ip=${LOCAL_IP} log=${LOG_FILE}"
exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"

```

#### D:DP16EP16\-Dspark

```Bash
#!/usr/bin/env bash
# =============================================================================
# Decode：双节点 TP16 / DP16 / EP16，1M 上下文
# 保留 1110rc2 的模型、节点默认值、环境开关和引擎参数。
# 输入：$1=MODEL_PATH，$2=CHAT_TEMPLATE，$3=NNODES；未提供时使用环境变量/原默认值。
# LOCAL_IP / MASTER_IP 可由部署平台注入；兼容 P_IP、D0_IP... 和 NODE_RANK。
# 公共调优仍来自镜像 /root/env-dspark.sh
# =============================================================================
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
SGLANG_DEPLOY_ROLE=decode

# ============================ 2. 节点 / 端口 ============================
export NODE_RANK="${NODE_RANK:-0}"
export NNODES="${3:-${NNODES:-2}}"
export D0_IP="${D0_IP:-12.6.14.31}"
export D1_IP="${D1_IP:-12.6.14.34}"
case "${NODE_RANK}" in
  0) export LOCAL_IP="${LOCAL_IP:-${D0_IP}}" ;;
  1) export LOCAL_IP="${LOCAL_IP:-${D1_IP}}" ;;
  *) echo "[ERROR] decode 的 NODE_RANK 只能为 0/1" >&2; exit 2 ;;
esac
export MASTER_IP="${MASTER_IP:-${D0_IP}}"
export PORT="${PORT:-30125}"
export DIST_PORT="${DIST_PORT:-5118}"
export BOOTSTRAP_PORT="${BOOTSTRAP_PORT:-8998}"
export DIST_INIT_ADDR="${DIST_INIT_ADDR:-${MASTER_IP}:${DIST_PORT}}"
[[ "${NNODES}" == "2" ]] || { echo "[ERROR] decode 要求 NNODES=2，当前为 ${NNODES}" >&2; exit 2; }

# ============================ 3. 模型 / 模板 / 镜像路径 ============================
export MODEL_PATH="${1:-${MODEL_PATH:-/model/300b_1024_ep3_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261021}}"
export CHAT_TEMPLATE="${2:-${CHAT_TEMPLATE:-${MODEL_PATH}/Spark-ChatTemplate_1024_infer.jinja}}"
export DRAFT_MODEL_PATH="${DRAFT_MODEL_PATH:-${MODEL_PATH}/draft}"
readonly MODEL_PATH CHAT_TEMPLATE
export ROCSHMEM_TOPO_FILE_FORCE="${ROCSHMEM_TOPO_FILE_FORCE:-/root/topo.config}"
export MOONCAKE_MASTER_METRICS_PORT="${MOONCAKE_MASTER_METRICS_PORT:-9014}"

# ============================ 4. 日志 / 缓存目录 ============================
export RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"
export RUN_TS="${RUN_TS:-${RUN_ID}}"
export LOG_DIR="${LOG_DIR:-${SCRIPT_DIR}/log/d${NODE_RANK}}"
export SERVE_LOG="${SERVE_LOG:-${LOG_DIR}/dp16ep16_d_rank${NODE_RANK}_${RUN_TS}.log}"
export TRITON_CACHE_DIR="${TRITON_CACHE_DIR:-/tmp/sglang-d-triton/${RUN_ID}/rank${NODE_RANK}}"

# ============================ 5. 网络 / IB ============================
export NET_IFACE="${NET_IFACE:-ib0}"
export IB_DEVICES="${IB_DEVICES:-shca_0,shca_1,shca_2,shca_3}"
export NCCL_SOCKET_IFNAME="${NET_IFACE}"
export GLOO_SOCKET_IFNAME="${NET_IFACE}"
export NCCL_IB_HCA="${IB_DEVICES}"
export ROCSHMEM_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export MC_ALLOWED_IBV_DEVICES="${IB_DEVICES}"
export SGLANG_HOST_IP="${LOCAL_IP}"
export NO_PROXY="localhost,127.0.0.1,${D0_IP},${D1_IP}"
export no_proxy="${NO_PROXY}"

# ============================ 6. 引擎开关 / 角色固定区 ============================
# 以下沿用 1110rc2 的角色值；固定赋值会覆盖镜像公共层及外部同名变量。
# DeepEP dispatch=128 配套 1 GiB 共享堆，保留硬赋值。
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

# ============================ 7. Mooncake / PD 传输 ============================
# 本角色没有额外的 Mooncake 地址赋值；通信设备已在网络区配置。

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

  # ---- 并行拓扑：TP16 / DP16 / EP16 ----
  --tp-size 16
  --dp-size 16
  --enable-dp-attention
  --enable-dp-lm-head
  --enable-dp-attention-local-control-broadcast
  --ep-size 16
  --moe-dense-tp-size 1

  # ---- MoE / 通信 ----
  --moe-a2a-backend deepep
  --deepep-mode low_latency
  --deepep-dispatcher-output-dtype int8

  # ---- 上下文 / 显存 / KV / 请求容量 ----
  --dtype bfloat16
  --mem-fraction-static 0.85
  --chunked-prefill-size 1024
  --max-prefill-tokens 1024
  --max-running-requests 32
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

  # ---- 通信 / CUDA Graph（decode breakable，bs 1..8） ----
  --disable-custom-all-reduce
  --cuda-graph-backend-decode breakable
  --cuda-graph-max-bs-decode 8
  --cuda-graph-bs-decode 1 2 3 4 5 6 7 8
  --cuda-graph-backend-prefill disabled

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
)

# ============================ 10. 日志准备 / 启动 ============================
mkdir -p "${LOG_DIR}" "${TRITON_CACHE_DIR}"
# exec 保留模型进程的退出状态，并让服务直接接收容器信号。
exec > >(tee -a "${SERVE_LOG}") 2>&1
echo "[INFO] role=${SGLANG_DEPLOY_ROLE} rank=${NODE_RANK}/${NNODES} local_ip=${LOCAL_IP} log=${SERVE_LOG}"
echo "[INFO] DeepEP dispatch=${SGLANG_DEEPEP_NUM_MAX_DISPATCH_TOKENS_PER_RANK} ROCSHMEM_HEAP_SIZE=${ROCSHMEM_HEAP_SIZE}"
exec python3 -m sglang.launch_server "${SERVER_ARGS[@]}"

```

#### D:DP16EP32\-Dspark\-1M

```Bash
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
export MODEL_PATH="${1:-${MODEL_PATH:-/model/300b_1024_ep3_main_w4a8_flexsmooth_ssz_dspark_w8a8_ssz_20261021}}"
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

```

#### Router：

```Bash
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
```

