#!/usr/bin/env bash
set -euo pipefail
export KVCACHE_PACKAGE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KVCACHE_INSTANCE_ENV="$KVCACHE_PACKAGE_ROOT/env/prefill_p0_rank0.sh"
export KVCACHE_INSTANCE_PARAMS="$KVCACHE_PACKAGE_ROOT/params/prefill_p0_rank0.json"
source "$KVCACHE_PACKAGE_ROOT/env/common.sh"
source "$KVCACHE_INSTANCE_ENV"
exec bash "$KVCACHE_PACKAGE_ROOT/templates/prefill.sh" "$@"
