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
    record OK verify "${#GW_ALL[@]}/${#GW_ALL[@]} online + kuraAvailable"
else
    record FAIL verify "四台网关的身份或在线状态未通过核验"
    exit 1
fi
