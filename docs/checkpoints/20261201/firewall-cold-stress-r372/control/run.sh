#!/bin/bash
# R372 host driver. R369 saw the firewall and NAT publication fail at two cold boots of the release set
# ("Incomplete firewall publication response"). R370 (6 readings) and R371 (4 boots) did not see it again.
# This round boots the untouched release set eight more times; after every boot it reads the Java side and
# captures the worker's own journal lines, so that a repeat would name the worker's reason.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/firewall-cold-stress-r372"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh fw.sh main.sh units.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r372/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r372; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
F=("${d[@]}" exec "$id" bash /srv/yofc-r372/fw.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r372/main.sh)
U=("${d[@]}" exec "$id" bash /srv/yofc-r372/units.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 25; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
journal() { "${g[@]}" bash -ec 'journalctl --no-pager -o short-precise > /srv/yofc-r372/journal-'"$1"'.log'; "${d[@]}" cp "$id:/srv/yofc-r372/journal-$1.log" "$r/evidence/journal-$1.log"; }
wait_kura
record fw-install-boot "${F[@]}" install-boot; journal install-boot; record units-install-boot "${U[@]}"; record main-install-boot "${M[@]}"
for i in 1 2 3 4 5 6 7 8; do
    cold
    record "fw-cold-$i" "${F[@]}" "cold-$i"
    journal "cold-$i"
    record "units-cold-$i" "${U[@]}"
    record "main-cold-$i" "${M[@]}"
done
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='./*.dp' --exclude='*password*' --exclude='https-*.pem' --exclude='journal-*.log' -C /srv/yofc-r372 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r372-firewall-cold-stress []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-firewall-cold-stress-r372-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r372 done $(date +%H:%M:%S)"
