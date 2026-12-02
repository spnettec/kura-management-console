#!/bin/bash
set -euo pipefail
umask 077
base="$PWD/.management-restart-20261201"
r="$base/nm-native-startup-r113"
vm=$(cat "$r/private/vm")
test "$vm" = '{1661df86-3a51-4682-adb7-40a23d0de47f}'
test "$(cat "$r/evidence/guest-final-observation.exit")" = 0
if test "${1:-}" != --verify-stopped; then
test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = running
bash "$r/control/ssh.sh" root bash -ec '
test "$(hostname)" = yofc-nm-native-startup-r113-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = af9e47dc-b105-41f8-b66d-58ef6d971d3d
cd /srv/yofc-r113
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test ! -e /var/lib/kura-management-agent/nm-ownership
test ! -e /var/lib/kura-management-nm-writer
systemctl show -P MainPID kura.service
dpkg-query -W kura-management-agent kura-management-nm-observer network-manager kura-core kura-networking
sha256sum /usr/bin/yofc-management-agent /usr/lib/systemd/system/kura-management-nm-writer.socket /usr/lib/systemd/system/kura-management-nm-writer@.service
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = 0
systemctl poweroff --no-block
' > "$r/evidence/final-installed.log" 2>&1
for i in $(seq 1 120); do
  if test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = stopped; then break; fi
  sleep 1
done
fi
test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = stopped
prlctl list -a -o uuid,status,name --no-header > "$r/evidence/parallels-final.txt"
awk -v id="$vm" '$1==id' "$r/evidence/parallels-final.txt" > "$r/evidence/parked.txt"
diff -u "$r/evidence/parallels-before.txt" <(awk -v id="$vm" '$1!=id' "$r/evidence/parallels-final.txt")
orbctl list --running > "$r/evidence/orb-final.txt"
docker --context orbstack ps --format '{{.ID}} {{.Names}}' | awk '!/r113/' > "$r/evidence/docker-final.txt"
diff -u <(awk 'NR>1{print $1,$2,$3,$4,$5,$NF}' "$r/evidence/orb-before.txt") <(awk 'NR>1{print $1,$2,$3,$4,$5,$NF}' "$r/evidence/orb-final.txt")
for id in e713a7a36ee9 f5fb5a8db9a7 e8af425a0962; do
  grep -F "$id " "$r/evidence/docker-before.txt" | cmp - <(grep -F "$id " "$r/evidence/docker-final.txt")
done
source_home="$base/release-r37/parallels/YOFC E2E ARM64 R37 20261201.pvm"
python3 -B kura-management-console/docs/e2e-scripts-20261126/deployment-preflight.py --vm-uuid '{b4ab518d-9b17-4e1b-84ee-8a0683ccfe0b}' --snapshot '{e9802f1a-7226-45f6-8b26-292640a5a1c4}' --vm-home "$source_home" --require-current-snapshot > "$r/evidence/source-final.json"
cmp "$r/evidence/source-before.log" "$r/evidence/source-final.json"
printf '0\n' > "$r/evidence/park.exit"
cat "$r/evidence/parked.txt"
