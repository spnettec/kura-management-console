#!/bin/bash
# R387 host driver: the release set with the Agent from the branch head 23508ca (the R335 package, which carries the
# fix that recognises the firewall-ordered Networking drop-in) and Networking from 3b40be2 (R386): fresh install,
# cold boot, then kura-networking purged with plain dpkg and a cold boot without it - the agent must start and keep
# running (user decision of 2026-12-08: the agent does not depend on Kura's Networking) - then, once the Root pairs
# again, the package installed again and a final cold boot.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/agent-head-r387"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh fw.sh main.sh fwstate.sh disp.sh verify.py read.py cycle-one.sh agent-state.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r387/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r387; test ! -e root; stat -c "%d:%i" / > root; cat root'
"${g[@]}" stat -c %d / > "$r/evidence/guest-root-device"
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
wait_kura
record installed-main "${M[@]}"
record fw-install-boot "${F[@]}" install-boot
record read-install-boot "${R[@]}" install-boot ACNGDW
record agent-install-boot "${A[@]}"
record state-install-boot "${S[@]}"
cold
record fw-cold-1 "${F[@]}" cold-1
record main-cold-1 "${M[@]}"
record read-cold-1 "${R[@]}" cold-1 ACNGDW
record agent-cold-1 "${A[@]}"
record state-cold-1 "${S[@]}"
n=1
while test "$n" -lt 4 && refused; do n=$((n + 1)); cold; record "fw-cold-$n" "${F[@]}" "cold-$n"; record "main-cold-$n" "${M[@]}"; record "read-cold-$n" "${R[@]}" "cold-$n" ACNGDW; record "agent-cold-$n" "${A[@]}"; record "state-cold-$n" "${S[@]}"; done
test "$n" -lt 4
record verify-undefined "${V[@]}" undefined
# ---- kura-networking purged with plain dpkg (Kura stopped), a cold boot without it, then installed again
record purge-networking "${g[@]}" bash /srv/yofc-r387/cycle-one.sh ACNGDW networking purge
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
