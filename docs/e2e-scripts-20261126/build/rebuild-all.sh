#!/bin/bash
# 从已登记源码构建三个交付物，本轮日志与制品存入新建的专用目录。
#   1. Core deb            kura/build-all.sh（正式入口，BUILD_DOCKER=0，arm64 deb 由第 5 阶段产出）
#   2. agent deb           agent/build-agent.py（stage → cargo test → cargo build → package）
#   3. 管理中心镜像         build-console.sh 从登记的 Git 提交构建 ARM64 镜像
# 三个都成功后写 release-manifest.json；任一失败则以非 0 退出。
set -uo pipefail
layout="$(cd "$(dirname "$0")" && pwd)" || exit 1
WS=/Users/heyoulin/iot-kura-develop/git
driver="$WS/kura-management-console/docs/e2e-scripts-20261126/build"
test -f "$layout/source-revisions.txt" || { echo "缺少工作目录的提交登记" >&2; exit 1; }
HERE=$(mktemp -d "$layout/rebuild.XXXXXXXX") || exit 1
echo "本轮构建目录 $HERE"
mkdir "$HERE/core" "$HERE/agent" "$HERE/console" || exit 1
cp "$layout/source-revisions.txt" "$HERE/source-revisions.txt" || exit 1
console_revision=$(awk '$1 == "kura-management-console" {print $2}' "$HERE/source-revisions.txt")
[[ "$console_revision" =~ ^[0-9a-f]{40}$ ]] || { echo "中心源码登记无效" >&2; exit 1; }
for repo in kura kura-management-agent; do
    registered=$(awk -v repo="$repo" '$1 == repo {print $2}' "$HERE/source-revisions.txt")
    [[ "$registered" =~ ^[0-9a-f]{40}$ ]] && [ "$(git -C "$WS/$repo" rev-parse HEAD)" = "$registered" ] || exit 1
    test -z "$(git -C "$WS/$repo" status --porcelain)" || exit 1
done
core_commit=$(git -C "$WS/kura" rev-parse HEAD) || exit 1
step() { printf '\n== %s ==\n' "$*"; }

step "1 Core deb：build-all.sh"
qualifier="$(date -u +%Y%m%d%H%M)"
touch "$HERE/core/build-start" || exit 1
echo "$qualifier" > "$HERE/core/build-all-qualifier.txt"
( cd "$WS/kura" && KURA_BUILD_QUALIFIER="$qualifier" BUILD_DOCKER=0 ./build-all.sh ) > "$HERE/core/build-all.log" 2>&1
rc=$?; echo "BUILD_ALL_RC=$rc" >> "$HERE/core/build-all.log"; echo "   build-all rc=$rc  qualifier=$qualifier"
[ "$rc" = 0 ] || exit "$rc"
target="$WS/kura/kura/distrib/kura-core/target"
shopt -s nullglob
fresh=()
for deb in "$target"/kura_*+api2~git*."${core_commit:0:7}"-1_arm64.deb; do
    if [[ "$deb" -nt "$HERE/core/build-start" ]]; then fresh+=("$deb"); fi
done
[ "${#fresh[@]}" = 1 ] || { echo "本轮未取得唯一匹配提交的 ARM64 Core deb" >&2; exit 1; }
test "$(git -C "$WS/kura" rev-parse HEAD)" = "$core_commit" || exit 1
CORE_DEB="$HERE/core/$(basename "${fresh[0]}")"
cp -p "${fresh[0]}" "$CORE_DEB" || exit 1
echo "   $CORE_DEB"

step "2 agent deb：build-agent.py stage test build package"
( cd "$HERE/agent" && export YOFC_AGENT_INPUT_LAYOUT="$layout/agent" YOFC_AGENT_WORK_DIR="$HERE/agent" &&
    export YOFC_ARM64_AGENT_TARGET="${YOFC_ARM64_AGENT_TARGET:-$layout/arm64-cargo-target}" &&
    python3 -B "$driver/build-agent.py" stage test build package ) > "$HERE/agent/build-agent.log" 2>&1
rc=$?; echo "   build-agent rc=$rc"
[ "$rc" = 0 ] || exit "$rc"
grep -E "^(stage|cargo-test|cargo-build|package) exit" "$HERE/agent/build-agent.log" | sed 's/^/   /'
grep -E "^test result:" "$HERE/agent/cargo-test.log" | awk '{p+=$4; f+=$6; i+=$8} END {printf "   cargo test: passed=%d failed=%d ignored=%d\n", p, f, i}'

step "3 管理中心镜像"
IMAGE_ID=$(bash "$driver/build-console.sh" "$WS/kura-management-console" "$console_revision" "$HERE/console/image" 2> "$HERE/console/build.log")
rc=$?; echo "   console build rc=$rc"
[ "$rc" = 0 ] || exit "$rc"
echo "   image $IMAGE_ID"

step "4 汇总"
CORE_SHA=$(shasum -a 256 "$CORE_DEB" | cut -d' ' -f1)
AGENT_JSON="$HERE/agent/release.json"
python3 - "$HERE/release-manifest.json" "$WS" "$CORE_DEB" "$CORE_SHA" "$AGENT_JSON" "$IMAGE_ID" "$qualifier" "$core_commit" "$console_revision" <<'PYEOF'
import json, subprocess, sys
out, ws, core, core_sha, agent_json, image, qualifier, core_commit, console_revision = sys.argv[1:]
def head(repo):
    return subprocess.check_output(['git', '-C', f'{ws}/{repo}', 'rev-parse', 'HEAD'], text=True).strip()
agent = json.load(open(agent_json))
manifest = {
    'failed': 0,
    'buildQualifier': qualifier,
    'core': {'deb': core, 'sha256': core_sha, 'revision': core_commit},
    'agent': {'deb': agent['package'], 'sha256': agent['sha256'], 'revision': agent['revision'],
              'bridgeVersion': agent['bridgeVersion'], 'bridgeSha256': agent['bridgeSha256'],
              'coreLoaderSha256': agent['coreLoaderSha256']},
    'console': {'image': image, 'revision': console_revision},
    'networking': {'revision': head('kura-networking')},
}
open(out, 'w').write(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
PYEOF
[ "$?" = 0 ] || exit 1
echo "REBUILD OK"
