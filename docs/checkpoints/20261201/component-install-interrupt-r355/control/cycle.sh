#!/bin/bash
# Host driver for one package: round A (install interruption) then round B (unpacked, configure, downgrade).
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
pkg=$1; name=$2; role=$3; tag=${4:-$name}   # tag: label prefix, when a round has to be redone
START=${START:-0}; END=${END:-99}
run=${RUN:-}   # passed to the guest as the work-directory suffix (use with tag)
record() { "$r/control/record.sh" "$@"; }
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r355-component-install-interrupt []'
P=("${d[@]}" exec "$id" bash /srv/yofc-r355/guest.sh "$pkg" "$name")
M=("${d[@]}" exec "$id" bash /srv/yofc-r355/main.sh)
U=("${d[@]}" exec "$id" bash /srv/yofc-r355/main-unconfigured.sh)
if test "$name" = deployment; then U=("${d[@]}" exec "$id" bash /srv/yofc-r355/main-gated.sh); fi   # Main is gated while Deployment is not configured
step() { local i=$1; shift; test "$i" -ge "$START" || return 0; test "$i" -le "$END" || return 0; record "${1/#$name/$tag}" "${@:2}"; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
}
step 0  "$name-install-purge-clean" "${P[@]}" install-purge-clean "$role" "$run"
step 1  "$name-install-interrupt" "${P[@]}" install-interrupt "$role" "$run"
step 2  "$name-install-verify" "${P[@]}" install-verify "$role" "$run"
if test "$START" -le 4; then cold; fi
step 4  "$name-install-cold-check" "${P[@]}" install-cold-check "$role" "$run"
step 5  "$name-install-cold-main" "${U[@]}"
step 6  "$name-install-resume" "${P[@]}" install-resume "$role" "$run"
step 7  "$name-install-resumed-main" "${M[@]}"
step 8  "$name-u-purge-clean" "${P[@]}" u-purge-clean "$role" "$run"
step 9  "$name-u-unpack" "${P[@]}" u-unpack "$role" "$run"
step 10 "$name-u-unpacked-main" "${U[@]}"
if test "$START" -le 11; then cold; fi
step 12 "$name-u-cold-check" "${P[@]}" u-cold-check "$role" "$run"
step 13 "$name-u-cold-main" "${U[@]}"
step 14 "$name-u-configure" "${P[@]}" u-configure "$role" "$run"
step 15 "$name-u-configured-main" "${M[@]}"
step 16 "$name-u-downgrade" "${P[@]}" u-downgrade "$role" "$run"
step 17 "$name-u-downgraded-main" "${M[@]}"
