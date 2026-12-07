#!/bin/bash
# R387 host driver, continuation 2 (run3.sh): the container of run2.sh after purge-networking-2 (exit 0), from the
# cold boot without kura-networking on. run2.sh stopped there silently (Orca restart). The scene and its purpose are
# described by run.sh; every label below is new (record.sh refuses duplicates).
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/agent-head-r387"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
M=("${d[@]}" exec "$id" bash /srv/yofc-r387/main.sh)
F=("${d[@]}" exec "$id" bash /srv/yofc-r387/fw.sh)
S=("${d[@]}" exec "$id" bash /srv/yofc-r387/fwstate.sh)
V=("${d[@]}" exec "$id" python3 /srv/yofc-r387/verify.py)
R=("${d[@]}" exec "$id" python3 /srv/yofc-r387/read.py)
A=("${d[@]}" exec "$id" bash /srv/yofc-r387/agent-state.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
refused() { "${g[@]}" test -e /var/lib/kura-legacy-firewall/boot-restore/refused.json; }
cold
record agent-without-networking-1 "${A[@]}"
record main-without-networking-1 "${M[@]}"
record read-without-networking "${R[@]}" without-networking ACGDW
sleep 30
record agent-without-networking-2 "${A[@]}"
cold
record agent-without-networking-3 "${A[@]}"
# the Root must pair again before the package is maintained (R374); boot again until it does (fast boots, dbus only)
tries=0
while test "$tries" -lt 8 && test "$("${g[@]}" stat -c %d /)" != "$(cat "$r/evidence/guest-root-device" 2>/dev/null || echo none)"; do
    tries=$((tries + 1))
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && break; sleep 2; done
done
wait_kura
record agent-paired-again "${A[@]}"
record reinstall-networking "${g[@]}" bash /srv/yofc-r387/cycle-one.sh ACNGDW networking reinstall
cold
record fw-final "${F[@]}" final
record main-final "${M[@]}"
record read-final "${R[@]}" final ACNGDW
record agent-final "${A[@]}"
record state-final "${S[@]}"
"${g[@]}" bash -c 'journalctl --no-pager -o short-precise > /srv/yofc-r387/journal.txt; wc -l /srv/yofc-r387/journal.txt'
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r387 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r387-agent-head []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-agent-head-r387-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r387 done $(date +%H:%M:%S)"

