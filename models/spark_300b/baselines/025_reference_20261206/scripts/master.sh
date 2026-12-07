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

