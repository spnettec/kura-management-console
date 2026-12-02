#!/bin/bash
# Historical entry point. Read-only verification of the original targets.
set -uo pipefail
. "$(dirname "$0")/e2e-common.sh"

step "01 核对部署目标和资源归属"
require_fresh_legacy_resources > "$LOG_DIR/resource-preflight.json" || {
        cat "$LOG_DIR/resource-preflight.json"; die "部署目标已占用或清单读取失败"
    }
require_cold_parallels || die "Parallels 测试基线未通过身份检查"
record OK wipe "目标资源未占用，Parallels 关机基线已核验"
