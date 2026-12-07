#!/usr/bin/env bash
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
export STORE_GLOBAL_SEGMENT_SIZE=50GB
export NODE_IP=10.113.129.24
export MASTER_HOST=10.113.129.24
export MASTER_PORT=50156
export METADATA_PORT=8095
export STORE_BIND_HOST=10.113.129.24
export STORE_PORT=50052
export STORE_HTTP_PORT=9300
export LOG_DIR="${KVCACHE_PACKAGE_ROOT}/log/store_0"

# Effective CLI (read-only summary; edit public config and generate a NEW package):
# enable_offload = "true"
