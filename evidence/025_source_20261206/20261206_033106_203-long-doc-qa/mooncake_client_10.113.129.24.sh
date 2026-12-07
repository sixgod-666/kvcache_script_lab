export MOONCAKE_OFFLOAD_FILE_STORAGE_PATH=/mnt/DFS_test4/yb_space/dfs_300B_14
export MOONCAKE_ENABLE_DFS=1
export MOONCAKE_DFS_FS_ADAPTER=posix
export MOONCAKE_DFS_ROOT_DIR=/mnt/DFS_test4/yb_space/dfs_300B_14
export MOONCAKE_DFS_ALLOCATOR_TYPE=bucket
export MOONCAKE_OFFLOAD_ENABLED=True
export MOONCAKE_OFFLOAD_STORAGE_BACKEND_DESCRIPTOR=distributed_storage_backend
export MOONCAKE_OFFLOAD_LOCAL_BUFFER_SIZE_BYTES=1048576
export MC_STORE_DFS_UNIFIED_BUFFER_SIZE_BYTES=0
export MC_DISABLE_HIP=1
export MOONCAKE_EXT_DIR=/guofy/packages/1203/mooncake/1227so/private/dist/
export MOONCAKE_DFS_BUCKET_CAPACITY=4294967296
export NODE_IP=10.113.129.24
export MASTER_HOST=10.113.129.24
export MASTER_PORT=${MASTER_PORT:-50156}
export METADATA_PORT=${METADATA_PORT:-8095}
export STORE_BIND_HOST=10.113.129.24
export STORE_PORT=${STORE_PORT:-50052}
export STORE_HTTP_PORT=${STORE_HTTP_PORT:-9300}
export STORE_GLOBAL_SEGMENT_SIZE=50GB
export MOONCAKE_PROTOCOL=${MOONCAKE_PROTOCOL:-rdma}
export RDMA_DEVICES=${RDMA_DEVICES:-shca_0,shca_1,shca_2,shca_3}
export MC_ALLOWED_IBV_DEVICES=${MC_ALLOWED_IBV_DEVICES:-$RDMA_DEVICES}
export MC_ENABLE_DEST_DEVICE_AFFINITY=${MC_ENABLE_DEST_DEVICE_AFFINITY:-1}
export MC_IB_GID_INDEX=${MC_IB_GID_INDEX:-0}
export MC_IB_PCI_RELAXED_ORDERING=${MC_IB_PCI_RELAXED_ORDERING:-0}
export MC_CUSTOM_TOPO_JSON=/root/topo-custom.json
export MC_MS_AUTO_DISC=1
unset MC_FORCE_TCP
unset LD_PRELOAD
export RUN_TS=${RUN_TS:-$(date +%Y%m%d_%H%M%S)}
nohup mooncake_client \
    --host=10.113.129.24 \
    --port="$STORE_PORT" \
    --master_server_address="$MASTER_HOST:$MASTER_PORT" \
    --metadata_server="http://$MASTER_HOST:$METADATA_PORT/metadata" \
    --protocol="$MOONCAKE_PROTOCOL" \
    --device_names="$RDMA_DEVICES" \
    --global_segment_size="$STORE_GLOBAL_SEGMENT_SIZE" \
    --enable_http_server=true \
    --http_port="$STORE_HTTP_PORT" \
    --enable_offload=true \
> 20261206_033106_mooncake_client_10.113.129.24.log 2>&1 &

