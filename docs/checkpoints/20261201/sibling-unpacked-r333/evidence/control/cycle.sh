#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack); id=$(cat "$e/id")
pkg=$1; name=$2; start=${3:-0}
record() { "$r/control/record.sh" "$@"; }
P=("${d[@]}" exec "$id" bash /srv/yofc-r333/guest.sh "$pkg" "$name")
M=("${d[@]}" exec "$id" bash /srv/yofc-r333/main.sh)
U=("${d[@]}" exec "$id" bash /srv/yofc-r333/main-unconfigured.sh)
step() { local i=$1; shift; test "$i" -ge "$start" || return 0; record "$1" "${@:2}"; }
step 0 "$name-baseline" "${P[@]}" baseline
step 1 "$name-purge-clean" "${P[@]}" purge-clean
step 2 "$name-unpack" "${P[@]}" unpack
step 3 "$name-unpacked-main" "${U[@]}"
if test "$start" -le 4; then
"${d[@]}" exec "$id" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 90); do "${d[@]}" exec "$id" systemctl is-active --quiet dbus 2>/dev/null && "${d[@]}" exec "$id" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
fi
step 5 "$name-cold-check" "${P[@]}" cold-check
step 6 "$name-cold-main" "${U[@]}"
step 7 "$name-configure" "${P[@]}" configure
step 8 "$name-configured-main" "${M[@]}"
step 9 "$name-downgrade" "${P[@]}" downgrade
step 10 "$name-downgraded-main" "${M[@]}"
