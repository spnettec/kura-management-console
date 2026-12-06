#!/bin/bash
# Host driver for one sibling package: baseline -> interrupt -> same-Root cold boot -> resume -> reinstall.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
pkg=$1; name=$2
record() { "$r/control/record.sh" "$@"; }
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r323-sibling-purge-interrupt []'
P=("${g[@]}" bash /srv/yofc-r323/purge-guest.sh "$pkg" "$name")
start=${3:-0}
step() { # index label command...
    local i=$1; shift
    test "$i" -ge "$start" || return 0
    record "$1" "${@:2}"
}
step 0 "$name-baseline" "${P[@]}" baseline
step 1 "$name-interrupt" "${P[@]}" interrupt
step 2 "$name-verify-interrupted" "${P[@]}" verify-interrupted
if test "$start" -le 3; then
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
fi
step 4 "$name-cold-check" "${P[@]}" cold-check
step 5 "$name-resume" "${P[@]}" resume
step 6 "$name-resumed-main" "${g[@]}" bash /srv/yofc-r323/main.sh
step 7 "$name-reinstall" "${P[@]}" reinstall
step 8 "$name-final-main" "${g[@]}" bash /srv/yofc-r323/main.sh
