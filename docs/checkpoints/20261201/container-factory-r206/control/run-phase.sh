#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
phase=$1
case "$phase" in configure|engine|create|cold|update|remove|absent) ;; *) exit 2;; esac
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r206-container-factory []'
engine="op-$(cat "$e/engine-id")"
create="op-$(cat "$e/create-id")"
update="op-$(cat "$e/update-id")"
delete="op-$(cat "$e/delete-id")"
pid=$(cat "$e/pid")
business=$(cat "$e/business-id")
for attempt in {1..65}; do
    if docker --context orbstack exec "$id" sh -ec 'ss -H -ltn "( sport = :443 )" | grep -q .'; then break; fi
    sleep .5
done
rc=0
docker --context orbstack exec -i -u kurad "$id" bash -s -- "$phase" "$engine" "$pid" "$create" "$update" "$delete" "$business" > "$e/$phase.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
umask 077
d=/opt/eclipse/kura/data/r206-factory
test ! -e "$d/$1.dispatch"
if test -e "$d/run"; then mv "$d/run" "$d/trigger-before-$1"; fi
set -C
printf '%s %s %s %s %s %s %s\n' "$1" "$2" "$3" "$4" "$5" "$6" "$7" > "$d/run"
for attempt in {1..100}; do
    if test -f "$d/$1.passed"; then cat "$d/$1.receipt"; exit 0; fi
    if test -f "$d/$1.failure"; then test ! -f "$d/$1.receipt" || cat "$d/$1.receipt"; cat "$d/$1.failure"; exit 7; fi
    sleep 1
done
exit 8
GUEST
printf 'actual-provider-%s\t%s\n' "$phase" "$rc" >> "$e/exit-codes.tsv"
cat "$e/$phase.log"
exit "$rc"
