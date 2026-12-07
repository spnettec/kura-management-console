#!/bin/bash
# R374 host driver. R372 saw the firewall and NAT publication fail at 1 of 8 cold boots: the boot script
# refused the site firewall restore ("Original firewall publication is pending") and the privileged worker refused
# every Kura publication of that boot ("UNPAIRED: original firewall request"). The scene was gone before the
# pending record could be read. This round boots the untouched release set again and again (at most 24 times);
# at the first boot whose reading shows a publication failure it stops, copies the firewall state directories,
# the Kura logs and the journal out, and leaves the container running for read-only inspection.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/firewall-cold-catch-r374"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh fw.sh main.sh units.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r374/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r374; test ! -e root; stat -c "%d:%i" / > root; sha256sum /etc/machine-id > machine.sha256; cat root'
F=("${d[@]}" exec "$id" bash /srv/yofc-r374/fw.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r374/main.sh)
U=("${d[@]}" exec "$id" bash /srv/yofc-r374/units.sh)
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 25; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
journal() { "${g[@]}" bash -ec 'journalctl --no-pager -o short-precise > /srv/yofc-r374/journal-'"$1"'.log'; "${d[@]}" cp "$id:/srv/yofc-r374/journal-$1.log" "$r/evidence/journal-$1.log"; }
failures() { grep "publication failures" "$r/evidence/fw-$1.log" | grep -o '[0-9]*$'; }
record fw-install-boot "${F[@]}" install-boot; journal install-boot; record units-install-boot "${U[@]}"; record main-install-boot "${M[@]}"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura-install-boot.log"
hit=""
for i in $(seq 1 24); do
    cold
    record "fw-cold-$i" "${F[@]}" "cold-$i"
    journal "cold-$i"
    record "units-cold-$i" "${U[@]}"
    record "main-cold-$i" "${M[@]}"
    "${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura-cold-$i.log"
    if test "$(failures "cold-$i")" != 0; then hit=$i; break; fi
done
printf 'failure seen at cold boot: %s\n' "${hit:-none in 24}" | tee "$r/evidence/hit.txt"
mkdir -p "$r/evidence/guest" "$r/evidence/caught"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' --exclude='journal-*.log' -C /srv/yofc-r374 . | tar -xf - -C "$r/evidence/guest"
if test -n "$hit"; then
    "${g[@]}" bash -ec 'cd /; tar -cf - var/lib/kura-legacy-firewall var/log/kura-console.log var/log/kura.log 2>/dev/null' | tar -xf - -C "$r/evidence/caught"
    record caught-state "${g[@]}" bash -ec 'find /var/lib/kura-legacy-firewall -printf "%M %u:%g %6s %TY-%Tm-%TdT%TH:%TM:%.2TS %p -> %l\n" | sort -k6; echo; for f in $(find /var/lib/kura-legacy-firewall -type f -name "*.json" | sort); do echo "== $f"; head -c 1500 "$f"; echo; done; echo; systemctl --failed --no-legend; echo "container left running for read-only inspection"'
    record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
    echo "=== r374 caught at cold-$hit; container kept: $id"
    exit 0
fi
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r374-firewall-cold-catch []'
"${d[@]}" rm "$id"
echo "removed container yofc-firewall-cold-catch-r374-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
echo "=== r374 done without a failure in 24 boots $(date +%H:%M:%S)"
