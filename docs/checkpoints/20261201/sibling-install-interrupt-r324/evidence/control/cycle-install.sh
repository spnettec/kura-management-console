#!/bin/bash
# Install interruption of one sibling package: clean purge -> interrupted dpkg -i (postinst lock timeout) -> same-Root cold boot -> dpkg --configure.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
pkg=$1; name=$2; start=${3:-0}
record() { "$r/control/record.sh" "$@"; }
P=("${g[@]}" bash -x /srv/yofc-r323/purge-guest.sh "$pkg" "$name")
step() { local i=$1; shift; test "$i" -ge "$start" || return 0; record "$1" "${@:2}"; }
step 0 "$name-install-purge-clean" "${P[@]}" purge-clean
step 1 "$name-install-interrupt" "${P[@]}" install-interrupt
step 2 "$name-install-verify" "${P[@]}" verify-install
if test "$start" -le 3; then
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
fi
step 4 "$name-install-cold-check" "${P[@]}" install-cold-check
step 5 "$name-install-cold-main" "${d[@]}" exec "$id" bash /srv/yofc-r323/main-unconfigured.sh
step 6 "$name-install-resume" "${P[@]}" install-resume
step 7 "$name-install-resumed-main" "${d[@]}" exec "$id" bash /srv/yofc-r323/main.sh
