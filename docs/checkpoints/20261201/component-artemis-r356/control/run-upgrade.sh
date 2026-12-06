#!/bin/bash
# Host driver of the upgrade: baseline, upgrade in place, legal Main, cold boot, final check, legal Main.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; d=(docker --context orbstack)
id=$(cat "$e/id"); g=("${d[@]}" exec -i "$id")
record() { "$r/control/record.sh" "$@"; }
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && return 0; sleep 2; done; return 1; }
P=("${d[@]}" exec "$id" bash /srv/yofc-r356e/upgrade-guest.sh)
record artemis-upgrade-baseline "${P[@]}" baseline
record artemis-upgrade "${P[@]}" upgrade
wait_kura
record artemis-upgraded-main "${d[@]}" exec "$id" bash /srv/yofc-r356e/main.sh
"${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
"${d[@]}" start "$id" >/dev/null
for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
record artemis-upgrade-cold-final "${P[@]}" cold-final
wait_kura
record artemis-upgrade-cold-main "${d[@]}" exec "$id" bash /srv/yofc-r356e/main.sh
