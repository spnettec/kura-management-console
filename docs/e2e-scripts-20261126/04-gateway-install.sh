#!/bin/bash
# 04 准备一台网关虚拟机并完成安装：依赖 → 网关发行包 → initialize → 两项本地授权 → 启动两个服务。
#    用法：04-gateway-install.sh <网关ID>      yofc-gw-1..3 为 OrbStack，yofc-gw-4 为 Parallels
set -uo pipefail
. "$(dirname "$0")/e2e-common.sh"
gw="${1:?usage: 04-gateway-install.sh <gateway-id>}"
case "$gw" in yofc-gw-[1-4]) ;; *) die "未知网关标识";; esac
files="$(gw_file_url "$gw")"
tty=""
[ "$(gw_kind "$gw")" = orb ] || tty=/dev/tty3       # Parallels：步骤摘要同步显示在 3 号文本终端

step "04 网关 ${gw}：准备虚拟机"
hashes=$(stage_gateway_packages) || die "发行包校验失败"
read -r core_sha agent_sha addons <<< "$hashes"
pair="$core_sha $agent_sha"
if [ -f "$E2E_ROOT/release-packages.txt" ] && [ "$hashes" != "$(cat "$E2E_ROOT/release-packages.txt")" ]; then
    die "网关六组件与此现场的初始清单不同"
fi
if [ -n "${E2E_RELEASE_HASHES:-}" ] && [ "$hashes" != "$E2E_RELEASE_HASHES" ]; then
    die "网关候选包与本轮开始时的摘要不同"
fi
if [ -n "${E2E_RELEASE_PAIR:-}" ] && [ "$pair" != "$E2E_RELEASE_PAIR" ]; then
    die "网关候选包与指定的 Core/Agent 配对不同"
fi
ensure_httpd
cp "$SCRIPT_DIR"/vm/gw-*.py "$SHARE_DIR/" || die "网关脚本复制失败"

if [ "$(gw_kind "$gw")" = orb ]; then
    names=$(orb_list_names) || die "无法读取 OrbStack 清单"
    if grep -qx "$gw" <<< "$names"; then die "${gw} 已存在，请保留该现场"; fi
    # 创建时要向 OrbStack 的镜像源取一次索引，偶发网络 EOF：退避后重试，最多 3 次，每次失败都记在输出里。
    for attempt in 1 2 3; do
        if orbctl create --arch arm64 --memory 2G --cpus 2 debian:trixie "$gw" >/dev/null 2>"$LOG_DIR/create-$gw.attempt$attempt.log"; then break; fi
        names=$(orb_list_names) || die "创建失败后无法核对 OrbStack 清单"
        if grep -qx "$gw" <<< "$names"; then die "${gw} 创建状态不明确，请保留现场"; fi
        [ "$attempt" -lt 3 ] || { cat "$LOG_DIR/create-$gw.attempt$attempt.log"; die "创建 ${gw} 失败（已尝试 ${attempt} 次）"; }
        note "创建 ${gw} 第 ${attempt} 次失败（$(tr -d '\n' < "$LOG_DIR/create-$gw.attempt$attempt.log" | cut -c1-120)），$((attempt * 10)) 秒后重试"
        sleep $((attempt * 10))
    done
    for i in $(seq 1 90); do orb run -m "$gw" -u root true >/dev/null 2>&1 && break; sleep 2; done
    orb run -m "$gw" -u root true >/dev/null 2>&1 || die "${gw} 未就绪"
    note "OrbStack 虚拟机 ${gw} 已创建"
else
    # 必须在停机状态下还原快照再冷启动，内存里才不会残留上一轮的任何状态。
    require_cold_parallels > "$LOG_DIR/parallels-before-restore.json" || die "Parallels 测试基线未通过身份检查"
    prlctl snapshot-switch "$PARALLELS_VM" --id "$PARALLELS_SNAPSHOT" --skip-resume >/dev/null || die "快照还原失败"
    require_cold_parallels --require-current-snapshot > "$LOG_DIR/parallels-after-restore.json" || die "无法确认原 VM 已还原至指定关机快照"
    prlctl start "$PARALLELS_VM" >/dev/null || die "Parallels 虚拟机启动失败"
    for i in $(seq 1 60); do parallels_exec_retry cat /proc/sys/kernel/random/boot_id >/dev/null 2>&1 && break; sleep 3; done
    note "Parallels 虚拟机已还原到基线并启动"
    if ! gw_run "$gw" "baseline-$gw" "$SCRIPT_DIR/vm/vm-baseline.sh" >/dev/null; then cat "$LOG_DIR/baseline-$gw.log"; die "基线不是干净的"; fi
    grep -q BASELINE-CLEAN "$LOG_DIR/baseline-$gw.log" || die "基线核验未通过"
    note "基线核验：$(grep -E 'uptime|kura packages' "$LOG_DIR/baseline-$gw.log" | tr '\n' ';')"
fi

step "网关 ${gw}：安装并初始化"
if gw_run "$gw" "install-$gw" "$SCRIPT_DIR/vm/vm-install.sh" \
        FILES="$files" CORE_URL="$files/packages/$core_sha.deb" AGENT_URL="$files/packages/$agent_sha.deb" CORE_SHA="$core_sha" AGENT_SHA="$agent_sha" ADDON_SHAS="${addons// /,}" TTY="$tty"; then
    guest_receipts() {
        awk -v prefix="$1 " '{sub(/\r$/, ""); if (index($0, prefix) == 1) print}' "$LOG_DIR/install-$gw.log" | sort -u
    }
    if [ "$(guest_receipts PACKAGE-PAIR)" != "PACKAGE-PAIR core=$core_sha agent=$agent_sha" ]; then
        record FAIL "install-$gw" "网关配对回执与发行包不一致"
        exit 1
    fi
    if [ -n "$addons" ] && [ "$(guest_receipts PACKAGE-SET)" != "PACKAGE-SET $hashes" ]; then
        record FAIL "install-$gw" "六组件安装回执与发行包不一致"
        exit 1
    fi
    record OK "install-$gw" "coreSha256=$core_sha agentSha256=$agent_sha ${addons:+addonSha256=${addons// /,} }$(grep -E '^(active|inactive|failed)' "$LOG_DIR/install-$gw.log" | tr '\n' ' ')"
    # 必须用 if：写成 [ … ] && { … } 时，OrbStack 网关（没有 tty）这一行以 1 结束，会变成脚本最终的退出码
    if [ "$tty" = /dev/tty3 ]; then vmshot "04-install-$gw-console" || true; fi
else
    record FAIL "install-$gw" "见 $LOG_DIR/install-$gw.log"
    exit 1
fi
