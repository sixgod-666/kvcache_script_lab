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

# ==================== L4/DFS专属参数 ====================
export MOONCAKE_ENABLE_DFS=1
export MOONCAKE_DFS_FS_ADAPTER=posix
export MOONCAKE_DFS_ROOT_DIR=__DFS_CACHE_ROOT__
export MOONCAKE_DFS_ALLOCATOR_TYPE=bucket
export MOONCAKE_DFS_BUCKET_CAPACITY=4294967296
export MOONCAKE_DFS_MAX_BUCKET_COUNT=4096
export MOONCAKE_DFS_EVICTION_HIGH_WATERMARK=0.80
export MOONCAKE_DFS_EVICTION_LOW_WATERMARK=0.60
export MOONCAKE_DFS_EVICTION_CHECK_INTERVAL=2
export MOONCAKE_DFS_DEFERRED_FREE_SECONDS=10
export MOONCAKE_OFFLOAD_DFS_HEARTBEAT_INTERVAL_SECONDS=30
# ==================== L4/DFS环境结束 ====================
exec mooncake_master \
  --default_kv_lease_ttl=30000 \
  --enable_offload=true \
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

