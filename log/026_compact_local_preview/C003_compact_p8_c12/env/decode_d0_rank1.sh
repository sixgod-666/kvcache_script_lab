#!/usr/bin/env bash
export LOCAL_IP=10.113.129.26
export P_IP=10.113.129.24
export NODE_RANK=1
export NNODES=2
export MASTER_IP=10.113.129.25
export PORT=30125
export DIST_PORT=5118
export DIST_INIT_ADDR=10.113.129.25:5118
export HIP_VISIBLE_DEVICES=0,1,2,3,4,5,6,7
export D0_IP=10.113.129.25
export D1_IP=10.113.129.26
export MOONCAKE_MASTER=10.113.129.24:50156
export MOONCAKE_TE_META_DATA_SERVER=http://10.113.129.24:8095/metadata
export MOONCAKE_LOCAL_HOSTNAME=10.113.129.26
export MOONCAKE_MASTER_METRICS_PORT=9014
export SGLANG_HOST_IP=10.113.129.26
export NO_PROXY=localhost,127.0.0.1,10.113.129.24,10.113.129.25,10.113.129.26
export no_proxy=localhost,127.0.0.1,10.113.129.24,10.113.129.25,10.113.129.26
export LOG_DIR="${KVCACHE_PACKAGE_ROOT}/log/decode_d0_rank1"

# Effective CLI (read-only summary; edit public config and generate a NEW package):
# enable-cache-report = true
