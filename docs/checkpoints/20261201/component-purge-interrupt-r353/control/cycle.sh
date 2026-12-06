#!/bin/bash
# Host driver for one package of the release set. Each round:
# baseline -> interrupted direct purge -> same-Root cold boot -> resume the purge -> cold boot with the package
# absent -> reinstall the retained deb -> cold boot -> legal Main.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
pkg=$1; name=$2; role=$3; start=${4:-0}
record() { "$r/control/record.sh" "$@"; }
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r353-component-purge-interrupt []'
P=("${g[@]}" bash /srv/yofc-r353/purge-guest.sh "$pkg" "$name")
step() { local i=$1; shift; test "$i" -ge "$start" || return 0; record "$1" "${@:2}"; }
cold() { # poweroff -> exited 0 -> start -> wait for D-Bus and the agent
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 90); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura-management-agent-v2 2>/dev/null && break; sleep 2; done
}
wait_kura() {
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && return 0; sleep 2; done
    return 1
}
main_step() { # index label: wait for Kura, then record the legal-Main check
    local i=$1 label=$2
    test "$i" -ge "$start" || return 0
    wait_kura
    record "$label" "${g[@]}" bash /srv/yofc-r353/main.sh
}
step 0 "$name-baseline" "${P[@]}" baseline "$role"
step 1 "$name-interrupt" "${P[@]}" interrupt "$role"
step 2 "$name-verify-interrupted" "${P[@]}" verify-interrupted "$role"
if test "$start" -le 3; then cold; fi
step 4 "$name-cold-check" "${P[@]}" cold-check "$role"
step 5 "$name-resume" "${P[@]}" resume "$role"
main_step 6 "$name-resumed-main"
step 7 "$name-absent-prepare" "${P[@]}" absent-prepare "$role"
if test "$start" -le 8; then cold; fi
step 9 "$name-absent-cold" "${P[@]}" absent-cold "$role"
main_step 10 "$name-absent-cold-main"
step 11 "$name-reinstall" "${P[@]}" reinstall "$role"
step 12 "$name-reinstalled-prepare" "${P[@]}" reinstalled-prepare "$role"
if test "$start" -le 13; then cold; fi
step 14 "$name-reinstalled-cold" "${P[@]}" reinstalled-cold "$role"
main_step 15 "$name-final-main"
