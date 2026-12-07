#!/bin/bash
# R373 host driver: a fresh install of the release set whose Core is the deb built from kura 9b62139d88 (the tag commit
# plus the lazy-bundle definition fix and the removal of the three phantom factory configurations). The check reads
# the installed factory snapshots, the product REST and the Kura log; then one cold boot and the same check again.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/phantom-fresh-r373"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh phantom.py fw.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r373/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r373; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
P=("${d[@]}" exec "$id" python3 /srv/yofc-r373/phantom.py)
F=("${d[@]}" exec "$id" bash /srv/yofc-r373/fw.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r373/main.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
wait_kura
record installed-main "${M[@]}"
record phantom-install-boot "${P[@]}" install-boot
record fw-install-boot "${F[@]}" install-boot
cold
record fw-cold-1 "${F[@]}" cold-1
record phantom-cold-1 "${P[@]}" cold-1
record main-cold-1 "${M[@]}"
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r373 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r373-phantom-fresh []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-phantom-fresh-r373-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r373 fresh install done $(date +%H:%M:%S)"
