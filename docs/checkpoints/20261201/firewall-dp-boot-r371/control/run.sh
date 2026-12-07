#!/bin/bash
# R371 host driver: does the R369 pattern (a DP installed, Driver and Asset instantiated, the DP uninstalled, its
# configurations left behind) make the firewall and NAT publication fail at the next cold boot? The firewall reading
# and the worker's journal are taken after every boot; the instances are deleted before the last cold boot.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/firewall-dp-boot-r371"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
dp="$b/abplc-factory-r208/artifacts/versioned-successor/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"
test "$(shasum -a 256 "$dp" | cut -c1-64)" = e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh dp.py fw.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r371/$f"; done
"${d[@]}" cp "$dp" "$id:/srv/yofc-r371/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r371; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
P=("${d[@]}" exec "$id" python3 /srv/yofc-r371/dp.py)
F=("${d[@]}" exec "$id" bash /srv/yofc-r371/fw.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r371/main.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
journal() { "${g[@]}" bash -ec 'journalctl --no-pager -o short-precise > /srv/yofc-r371/journal-'"$1"'.log'; "${d[@]}" cp "$id:/srv/yofc-r371/journal-$1.log" "$r/evidence/journal-$1.log"; }
wait_kura
record installed-main "${M[@]}"
record fw-install-boot "${F[@]}" install-boot
journal install-boot
record dp-install "${P[@]}" install
record dp-instantiate "${P[@]}" instantiate
cold; record fw-dp-present "${F[@]}" dp-and-instances-present; journal dp-present; record main-dp-present "${M[@]}"
record dp-uninstall "${P[@]}" uninstall
cold; record fw-instances-without-dp "${F[@]}" instances-without-dp; journal instances-without-dp; record main-instances-without-dp "${M[@]}"
record dp-delete-instances "${P[@]}" delete
cold; record fw-nothing-left "${F[@]}" nothing-left; journal nothing-left; record main-nothing-left "${M[@]}"
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='./*.dp' --exclude='*password*' --exclude='https-*.pem' --exclude='journal-*.log' -C /srv/yofc-r371 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r371-firewall-dp-boot []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-firewall-dp-boot-r371-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r371 done $(date +%H:%M:%S)"
