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

# ==================== L4/DFS专属参数 ====================
export MOONCAKE_ENABLE_DFS=1
export MOONCAKE_OFFLOAD_ENABLED=True
export MOONCAKE_DFS_FS_ADAPTER=posix
export MOONCAKE_DFS_ROOT_DIR=__DFS_CACHE_ROOT__
export MOONCAKE_DFS_ALLOCATOR_TYPE=bucket
export MOONCAKE_DFS_BUCKET_CAPACITY=4294967296
export MOONCAKE_OFFLOAD_FILE_STORAGE_PATH=__DFS_CACHE_ROOT__
export MOONCAKE_OFFLOAD_STORAGE_BACKEND_DESCRIPTOR=distributed_storage_backend
export MOONCAKE_OFFLOAD_LOCAL_BUFFER_SIZE_BYTES=1048576
export MC_STORE_DFS_UNIFIED_BUFFER_SIZE_BYTES=0
export MC_DISABLE_HIP=1
# ==================== L4/DFS环境结束 ====================
exec env -u MC_FORCE_TCP -u LD_PRELOAD mooncake_client \
  --enable_offload=true \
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

