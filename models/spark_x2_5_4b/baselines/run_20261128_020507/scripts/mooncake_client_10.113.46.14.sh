export MOONCAKE_LOCAL_HOSTNAME=10.113.46.14
export MOONCAKE_TE_META_DATA_SERVER=http://10.113.46.14:8095/metadata
export MASTER_HOST=10.113.46.14
export STORE_BIND_HOST=10.113.46.14
export MC_ENABLE_DEST_DEVICE_AFFINITY=1
export MC_IB_GID_INDEX=0
export MC_IB_PCI_RELAXED_ORDERING=0
export MC_STORE_CLIENT_METRIC=1
nohup /mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/tools/no_thp_exec_portable_x86_64/no_thp_exec_static /usr/bin/numactl --interleave=all -- mooncake_client \
    --master_server_address=10.113.46.14:50156 \
    --metadata_server=http://10.113.46.14:8095/metadata \
    --host=10.113.46.14 \
    --port=50052 \
    --enable_http_server \
    --http_port=9300 \
    --protocol=rdma \
    --device_names=shca_0,shca_1,shca_2,shca_3 \
    --global_segment_size=180GB \
    --minloglevel=0 \
    --logtostderr=False \
    --alsologtostderr \
> 20261128_020507_mooncake_client_10.113.46.14.log 2>&1 &

