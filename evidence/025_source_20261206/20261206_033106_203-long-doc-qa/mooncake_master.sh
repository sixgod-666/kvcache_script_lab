export MOONCAKE_DFS_BUCKET_CAPACITY=4294967296
export MOONCAKE_DFS_MAX_BUCKET_COUNT=4096
export MOONCAKE_DFS_READY_BUCKET_COUNT=4
export MOONCAKE_EXT_DIR=/guofy/packages/1203/mooncake/1227so/private/dist/
export NODE_IP=10.113.129.24
export MASTER_BIND_HOST=10.113.129.24
export MASTER_PORT=${MASTER_PORT:-50156}
export MASTER_METRICS_PORT=${MASTER_METRICS_PORT:-9014}
export METADATA_BIND_HOST=10.113.129.24
export METADATA_PORT=${METADATA_PORT:-8095}
export CLIENT_TTL=${CLIENT_TTL:-60}
export RUN_TS=${RUN_TS:-$(date +%Y%m%d_%H%M%S)}
export MOONCAKE_ENABLE_DFS=1
export MOONCAKE_DFS_FS_ADAPTER=posix
export MOONCAKE_DFS_ROOT_DIR=/mnt/DFS_test4/yb_space/dfs_300B_14
export MOONCAKE_DFS_ALLOCATOR_TYPE=bucket
export MOONCAKE_DFS_EVICTION_HIGH_WATERMARK=0.80
export MOONCAKE_DFS_EVICTION_LOW_WATERMARK=0.60
export MOONCAKE_DFS_EVICTION_CHECK_INTERVAL=2
export MOONCAKE_DFS_DEFERRED_FREE_SECONDS=10
export MOONCAKE_OFFLOAD_DFS_HEARTBEAT_INTERVAL_SECONDS=30
nohup mooncake_master \
    --eviction_high_watermark_ratio=0.8 \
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
    --default_kv_lease_ttl=30000 \
    --enable_offload=true \
> 20261206_033106_mooncake_master.log 2>&1 &

