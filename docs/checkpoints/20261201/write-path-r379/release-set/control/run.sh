#!/bin/bash
# R379 host driver: the release set with the Core built from kura f6bd726ac3 (an update for a pid without a
# definition is refused; the writer waits for a self-configuring component to take its update).
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/write-path-r379"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh verify.py dp.py fw.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r379/$f"; done
dp="$b/abplc-factory-r208/artifacts/versioned-successor/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"
test "$(shasum -a 256 "$dp" | cut -c1-64)" = e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc
"${d[@]}" cp "$dp" "$id:/srv/yofc-r379/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp"
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r379; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
V=("${d[@]}" exec "$id" python3 /srv/yofc-r379/verify.py)
P=("${d[@]}" exec "$id" python3 /srv/yofc-r379/dp.py)
F=("${d[@]}" exec "$id" bash /srv/yofc-r379/fw.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r379/main.sh)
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
record fw-install-boot "${F[@]}" install-boot
record dp-before "${P[@]}" before
record dp-install "${P[@]}" install
record dp-instantiate "${P[@]}" instantiate
record verify-undefined "${V[@]}" undefined
record verify-regression "${V[@]}" regression
record verify-window-b "${V[@]}" window-b
record verify-window-c "${V[@]}" window-c
record dp-uninstall "${P[@]}" uninstall
record verify-orphan "${V[@]}" orphan
record dp-reinstall "${P[@]}" reinstall
record verify-back "${V[@]}" back
record dp-cleanup "${P[@]}" cleanup
cold
record fw-cold-1 "${F[@]}" cold-1
record main-cold-1 "${M[@]}"
record verify-regression-cold "${V[@]}" regression
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='./*.dp' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r379 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r379-write-path []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-write-path-r379-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r379 done $(date +%H:%M:%S)"
