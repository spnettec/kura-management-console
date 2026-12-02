#!/bin/bash
# 00 一键完整部署：3 台 OrbStack + 1 台 Parallels 作为网关，管理中心跑在 Docker。
#    任一步失败立即停止并以非 0 退出；每步结果追加到 $E2E_ROOT/steps.tsv。
#
#    用法：
#      GATEWAY_MANIFEST=<六组件发行清单绝对路径>  E2E_ROOT=<工作目录> \
#      ./00-run-all.sh
set -uo pipefail
if [ -n "${GATEWAY_MANIFEST:-}" ]; then
    case "$GATEWAY_MANIFEST" in /*) ;; *) export GATEWAY_MANIFEST="$PWD/$GATEWAY_MANIFEST";; esac
fi
cd "$(dirname "$0")"
export CORE_DEB="${CORE_DEB:-}" AGENT_DEB="${AGENT_DEB:-}"
: "${E2E_ROOT:?请设置独立验收目录的绝对路径}"
case "$E2E_ROOT" in /*) ;; *) printf '%s\n' "请使用独立验收目录的绝对路径" >&2; exit 1;; esac
if [ -e "$E2E_ROOT" ]; then
    contents=$(ls -A "$E2E_ROOT") || exit 1
    [ -z "$contents" ] || { printf '%s\n' "请保留旧现场，选择空的验收目录" >&2; exit 1; }
fi
export E2E_ROOT
. ./e2e-common.sh

snapshot_args=()
if [ -n "${GATEWAY_MANIFEST:-}" ]; then snapshot_args=(--snapshot "$E2E_ROOT/gateway-manifest.json"); fi
E2E_RELEASE_HASHES=$(stage_gateway_packages "${snapshot_args[@]}") || die "无法准备本轮发行包"
read -r core_sha agent_sha addons <<< "$E2E_RELEASE_HASHES"
printf '%s %s\n' "$core_sha" "$agent_sha" > "$E2E_ROOT/release-pair.txt" || die "无法记录发行配对"
if [ -n "$addons" ]; then
    export GATEWAY_MANIFEST="$E2E_ROOT/gateway-manifest.json"
    printf '%s\n' "$E2E_RELEASE_HASHES" > "$E2E_ROOT/release-packages.txt" || die "无法记录六组件摘要"
fi
export E2E_RELEASE_HASHES
step "YOFC Kura E2E 部署开始   $(date '+%Y-%m-%d %H:%M:%S')"
note "E2E_ROOT = $E2E_ROOT"
failed=""
for part in 01-wipe 02-ca 03-console; do
    bash "./$part.sh" || { failed="$part"; break; }
done
if [ -z "$failed" ]; then
    for gw in "${GW_ALL[@]}"; do
        for part in 04-gateway-install 05-gateway-enroll; do
            bash "./$part.sh" "$gw" || { failed="$part $gw"; break; }
        done
        [ -z "$failed" ] || break
    done
fi
[ -n "$failed" ] || { bash ./06-verify.sh || failed="06-verify"; }

echo
step "结果"
column -t -s "$(printf '\t')" "$E2E_ROOT/steps.tsv"
if [ -n "$failed" ]; then echo "FAILED at: $failed"; exit 1; fi
if [ "$(grep -c FAIL "$E2E_ROOT/steps.tsv")" != 0 ]; then echo "有失败的步骤"; exit 1; fi
echo "ALL STEPS PASSED"
