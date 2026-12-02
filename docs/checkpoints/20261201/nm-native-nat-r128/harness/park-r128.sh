#!/bin/bash
set -euo pipefail
umask 077
base="$PWD/.management-restart-20261201"
b="$base/nm-native-nat-r128"
vm=$(cat "$b/private/vm")
test "$vm" = "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["parallels"]["id"])' "$b/evidence/clone-after-restore.log")"
test "$(prlctl list -o uuid --no-header | xargs)" = "$vm"
boot=${R128_BOOT_ID:-$(awk '$1=="current-boot"{print $2}' "$b/evidence/new-identity.txt")}
sshcmd=(bash "$b/control/ssh.sh" root)
"${sshcmd[@]}" bash -s -- "$boot" <<'GUEST'
set -euo pipefail
umask 077
cd /srv/yofc-r128
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test -s operation.id
stat -c '%n dev=%d ino=%i' / /var/lib/kura-management-nm-writer
printf 'Current handover %s\n' "$(cat operation.id)"
if test -s matrix-operation.id; then printf 'Matrix %s\n' "$(cat matrix-operation.id)"; fi
cat /proc/sys/kernel/random/boot_id
dpkg-query -W kura-management-agent kura-management-nm-observer kura-core kura-networking
sha256sum /usr/bin/yofc-management-agent /var/lib/kura-management-nm-writer/nm-ownership/"$(cat operation.id)".lease.json
if test -f /var/lib/kura-management-nm-writer/nm/nat-confirmed.json; then sha256sum /var/lib/kura-management-nm-writer/nm/nat-confirmed.json; fi
systemctl poweroff --no-block
GUEST
for i in $(seq 1 90); do
    test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" != stopped || break
    sleep 1
done
test "$(prlctl list -a -i "$vm" | sed -n 's/^State: //p')" = stopped
test -z "$(prlctl list -o uuid --no-header | xargs)"
prlctl list -a -o uuid,status,name --no-header > "$b/evidence/parallels-final.txt"
awk -v id="$vm" '$1==id' "$b/evidence/parallels-final.txt" > "$b/evidence/parked.txt"
cmp "$b/evidence/parallels-before.txt" <(awk -v id="$vm" '$1!=id' "$b/evidence/parallels-final.txt")
orbctl list --running > "$b/evidence/orb-final.txt"
cmp "$b/evidence/orb-before.txt" "$b/evidence/orb-final.txt"
docker --context orbstack ps --format '{{.ID}} {{.Names}}' > "$b/evidence/docker-final.txt"
cmp <(sort "$b/evidence/docker-before.txt") <(sort "$b/evidence/docker-final.txt")
preflight="$PWD/kura-management-console/docs/e2e-scripts-20261126/deployment-preflight.py"
source_vm='{b4ab518d-9b17-4e1b-84ee-8a0683ccfe0b}'
source_snap='{e9802f1a-7226-45f6-8b26-292640a5a1c4}'
source_home="$base/release-r37/parallels/YOFC E2E ARM64 R37 20261201.pvm"
python3 -B "$preflight" --vm-uuid "$source_vm" --snapshot "$source_snap" --vm-home "$source_home" --require-current-snapshot > "$b/evidence/source-final.json"
cmp "$b/evidence/source-before.log" "$b/evidence/source-final.json"
cat "$b/evidence/parked.txt"
printf 'No Parallels VM left running. Other VM and container identities remain the same.\n'
