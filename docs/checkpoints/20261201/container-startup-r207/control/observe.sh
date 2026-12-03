#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
phase=$1
[[ "$phase" =~ ^[a-z][a-z0-9-]{1,45}$ ]]
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r207-container-startup []'
pid=$(cat "$r/evidence/pid")
rc=0
docker --context orbstack exec -i -u kurad "$id" bash -s -- "$phase" "$pid" > "$r/evidence/observe-$phase.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
umask 077
d=/opt/eclipse/kura/data/r207-observer
test ! -e "$d/$1.dispatch"
if test -e "$d/run"; then mv "$d/run" "$d/run-before-$1"; fi
set -C
printf '%s %s\n' "$1" "$2" > "$d/run"
for attempt in {1..40}; do
    if test -f "$d/$1.passed"; then cat "$d/$1.receipt"; exit 0; fi
    if test -f "$d/failure"; then cat "$d/failure"; exit 7; fi
    sleep .5
done
exit 8
GUEST
printf 'observe-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
cat "$r/evidence/observe-$phase.log"
exit "$rc"
