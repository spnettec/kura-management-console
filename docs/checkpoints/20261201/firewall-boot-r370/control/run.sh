#!/bin/bash
# R370 host driver: a fresh release-set container, the firewall publication read after the installation boot and
# after each of four cold boots, then after a plain Kura restart in the last boot. Read-only in the guest.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/firewall-boot-r370"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh fw.sh main.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r370/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r370; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
F=("${d[@]}" exec "$id" bash /srv/yofc-r370/fw.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r370/main.sh)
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
record fw-boot-0 "${F[@]}" install-boot
for n in 1 2 3 4; do cold; record "fw-cold-$n" "${F[@]}" "cold-$n"; record "main-cold-$n" "${M[@]}"; done
"${g[@]}" systemctl restart kura; wait_kura
record fw-after-restart "${F[@]}" restart
record main-after-restart "${M[@]}"
mkdir -p "$r/evidence/guest"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' -C /srv/yofc-r370 . | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'tar -cf - -C / var/log/kura.log' | tar -xf - -C "$r/evidence/guest"
"${g[@]}" bash -ec 'journalctl --no-pager -o short-precise > /srv/yofc-r370/journal-final.log' && "${d[@]}" cp "$id:/srv/yofc-r370/journal-final.log" "$r/evidence/guest/journal-final.log"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r370-firewall-boot []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-firewall-boot-r370-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r370 done $(date +%H:%M:%S)"
