#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
tag=$1
phase=${2:-$1}
id=$(cat "$e/id")
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r195-no-dispatch-capacity none []'
if [[ -f "$r/private/proxy-port" ]]; then
    test ! -e "$r/private/proxy-port-active"
    mv "$r/private/proxy-port" "$r/private/proxy-port-old-$tag"
fi
node "$r/control/proxy.mjs" > "$e/proxy-$tag.log" 2>&1 &
pid=$!
cleanup(){ kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; }
trap cleanup EXIT
for n in {1..35}; do
    test -s "$r/private/proxy-port" && break
    kill -0 "$pid"
    sleep .2
done
test -s "$r/private/proxy-port"
rc=0
node "$r/control/browser.mjs" "$phase" "$tag" > "$e/runner-$tag.log" 2>&1 || rc=$?
printf 'browser-%s\t%s\n' "$tag" "$rc" >> "$e/exit-codes.tsv"
jq '{phase,pass,failure,count:(.choices|length),refused,archive}' "$e/browser-$tag.json"
exit "$rc"
