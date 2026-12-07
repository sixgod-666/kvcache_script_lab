#!/usr/bin/env bash
set -euo pipefail
export KVCACHE_PACKAGE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KVCACHE_INSTANCE_ENV="$KVCACHE_PACKAGE_ROOT/env/master_0.sh"
export KVCACHE_INSTANCE_PARAMS="$KVCACHE_PACKAGE_ROOT/params/master_0.json"
source "$KVCACHE_PACKAGE_ROOT/env/common.sh"
source "$KVCACHE_INSTANCE_ENV"
exec bash "$KVCACHE_PACKAGE_ROOT/templates/master.sh" "$@"
