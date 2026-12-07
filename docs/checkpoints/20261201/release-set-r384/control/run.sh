#!/bin/bash
# R384 host driver: the release set as the tag would point to it after a move - Core from kura 1a23894 (R379) and
# Networking from kura-networking 5f8d68f (R380), the other four packages as in the tag - on a fresh container:
# the installer's steps, readings after the installation boot and after cold boots, the two new behaviours in place
# (an update for a pid without a definition is refused; the disposition entry point answers).
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/release-set-r384"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh fw.sh main.sh fwstate.sh disp.sh verify.py read.py; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r384/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r384; test ! -e root; stat -c "%d:%i" / > root; cat root'
M=("${d[@]}" exec "$id" bash /srv/yofc-r384/main.sh)
F=("${d[@]}" exec "$id" bash /srv/yofc-r384/fw.sh)
S=("${d[@]}" exec "$id" bash /srv/yofc-r384/fwstate.sh)
D=("${d[@]}" exec "$id" bash /srv/yofc-r384/disp.sh)
V=("${d[@]}" exec "$id" python3 /srv/yofc-r384/verify.py)
R=("${d[@]}" exec "$id" python3 /srv/yofc-r384/read.py)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
closed() { "${g[@]}" test -e /var/lib/kura-legacy-firewall/boot-restore/closed-fallback.json; }
wait_kura
record installed-main "${M[@]}"
record fw-install-boot "${F[@]}" install-boot
record read-install-boot "${R[@]}" install-boot ACNGDW
record verify-undefined "${V[@]}" undefined
record verify-regression "${V[@]}" regression
record verify-window "${V[@]}" window-b
record state-install-boot "${S[@]}"
cold
record fw-cold-1 "${F[@]}" cold-1
record main-cold-1 "${M[@]}"
record read-cold-1 "${R[@]}" cold-1 ACNGDW
record state-cold-1 "${S[@]}"
n=1
while test "$n" -lt 4 && closed; do
    # R374: this boot's root device number changed; the R380 Networking left the gateway closed. Boot again.
    n=$((n + 1)); cold
    record "fw-cold-$n" "${F[@]}" "cold-$n"
    record "main-cold-$n" "${M[@]}"
    record "read-cold-$n" "${R[@]}" "cold-$n" ACNGDW
    record "state-cold-$n" "${S[@]}"
done
test "$n" -lt 4 || { echo "the Root did not pair again in $n boots"; exit 1; }
record verify-regression-cold "${V[@]}" regression
"${g[@]}" bash -c 'journalctl --no-pager -o short-precise > /srv/yofc-r384/journal.txt; wc -l /srv/yofc-r384/journal.txt'
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r384 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r384-release-set []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-release-set-r384-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r384 done $(date +%H:%M:%S)"
