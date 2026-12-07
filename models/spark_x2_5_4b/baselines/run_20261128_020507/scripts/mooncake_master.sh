export NODE_IP=10.113.46.14
export MASTER_BIND_HOST=10.113.46.14
export METADATA_BIND_HOST=10.113.46.14
nohup /mnt/DFS_test4/yb_space/xpro/kvcache_auto_test_small/tools/no_thp_exec_portable_x86_64/no_thp_exec_static /usr/bin/numactl --interleave=all -- mooncake_master \
    --rpc_port=50156 \
    --rpc_address=10.113.46.14 \
    --enable_http_metadata_server \
    --http_metadata_server_host=10.113.46.14 \
    --http_metadata_server_port=8095 \
    --rpc_enable_tcp_no_delay \
    --enable_metric_reporting \
    --metrics_port=9014 \
    --allocation_strategy=free_ratio_first \
    --eviction_ratio=0.2 \
    --eviction_high_watermark_ratio=0.8 \
    --minloglevel=0 \
    --logtostderr=False \
    --alsologtostderr \
> 20261128_020507_mooncake_master.log 2>&1 &

