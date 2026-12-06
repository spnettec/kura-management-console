#!/bin/bash
# Host driver for one package: baseline, interrupted upgrade, cold boot in the half-configured state, configure,
# settled check, downgrade to the release package.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); d=(docker --context orbstack)
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
pkg=$1; name=$2; role=$3; tag=${4:-$name}
record() { "$r/control/record.sh" "$@"; }
X=("${d[@]}" exec "$id" bash /srv/yofc-r363/x.sh "$pkg" "$name")
M=("${d[@]}" exec "$id" bash /srv/yofc-r363/main.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 3; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
    if test "$name" != deployment; then for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done || true; fi
    sleep 5
}
record "$tag-baseline" "${X[@]}" baseline "$role"
record "$tag-interrupt" "${X[@]}" interrupt "$role"
cold
record "$tag-cold-check" "${X[@]}" cold-check "$role"
if test "$name" = deployment; then record "$tag-cold-main" "${d[@]}" exec "$id" bash /srv/yofc-r363/main-gated.sh
else record "$tag-cold-main" "${d[@]}" exec "$id" bash /srv/yofc-r363/main-unconfigured.sh; fi
record "$tag-configure" "${X[@]}" configure "$role"
wait_kura
record "$tag-main" "${M[@]}"
record "$tag-settled" "${X[@]}" settled "$role"
record "$tag-downgrade" "${X[@]}" downgrade "$role"
wait_kura
record "$tag-downgraded-main" "${M[@]}"
