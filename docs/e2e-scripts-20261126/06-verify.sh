#!/bin/bash
# 06 终验：管理中心里 4 台网关都是 online=true 且 kuraAvailable=true。
set -uo pipefail
. "$(dirname "$0")/e2e-common.sh"

step "06 终验"
api login || die "管理员登录失败"
if ! api list | tee "$E2E_ROOT/verify.txt"; then
    record FAIL verify "无法读取完整网关清单"
    exit 1
fi
if python3 -B "$SCRIPT_DIR/gateway_status.py" "$E2E_ROOT/verify.txt"; then
    for gw in "${GW_ALL[@]}"; do
        if [ -e "$E2E_ROOT/release-packages.txt" ] || [ -e "$E2E_ROOT/gw/$gw/enrollment.json" ]; then
            api observe "$gw" || { record FAIL verify "无法读取 $gw 的已绑定身份"; exit 1; }
        fi
    done
    if [ -e "$E2E_ROOT/release-packages.txt" ] || [ -e "$E2E_ROOT/gw/${GW_ALL[0]}/enrollment.json" ]; then
        python3 -B "$SCRIPT_DIR/enrollment_evidence.py" cohort "$E2E_ROOT" || { record FAIL verify "逐机登记回执不匹配"; exit 1; }
    fi
    image_detail=""
    if [ -n "${GATEWAY_MANIFEST:-}" ] || [ -e "$E2E_ROOT/console-release.json" ]; then
        image=$(python3 -B "$SCRIPT_DIR/console_release.py" "$E2E_ROOT" final "${COMPOSE_PROJECT}-console-1") || { record FAIL verify "中心容器或镜像已变化"; exit 1; }
        image_detail=" consoleImage=$image"
    fi
    record OK verify "${#GW_ALL[@]}/${#GW_ALL[@]} online + kuraAvailable$image_detail"
else
    record FAIL verify "四台网关的身份或在线状态未通过核验"
    exit 1
fi
