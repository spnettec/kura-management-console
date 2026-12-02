#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = "$1"
test "$(cat /proc/sys/kernel/random/boot_id)" != "$2"
cd /srv/yofc-r128
boot=$(cat /proc/sys/kernel/random/boot_id)
printf 'Cold boot %s\n' "$boot"
stat -c '%n dev=%d ino=%i' / /var/lib/kura-management-nm-writer
sha256sum --strict -c evidence/cold-original.sha256
for attempt in $(seq 1 40); do
    if systemctl is-active --quiet NetworkManager.service && systemctl is-active --quiet kura-management-agent-v2.service &&
       test "$(systemctl show -P MainPID kura.service)" -gt 1; then break; fi
    sleep 1
done
systemctl show -p Id -p ActiveState -p Result -p MainPID -p ExecMainStartTimestampMonotonic \
    kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service \
    NetworkManager.service kura-management-agent-v2.service kura.service
journalctl -q -b -u kura-networking-shared-firewall-boot.service -u kura-management-nm-firewall-boot.service --no-pager | tail -22
main=$(systemctl show -P MainPID kura.service)
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
test "$main" -gt 1 && test "$agent" -gt 1
test "$(basename "$(readlink "/proc/$main/exe")")" = java
test "$(readlink "/proc/$main/fd/9")" = /run/kura-key-service/writers/lease.lock
test "$(sha256sum "/proc/$agent/exe" | awk '{print $1}')" = 820f89da3997060498eca7fb26abc0e1b592bd939f1eab5ff3f6a9af4636b285
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
test "$(awk '/^CapEff:/{print $2}' "/proc/$agent/status")" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' "/proc/$agent/status")" = 1
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 1
for role in lan wan wan-b; do
    if [[ "$role" = lan ]]; then dev=$(cat secondary); ip=192.0.2.12/24
    elif [[ "$role" = wan ]]; then dev=$(cat wan); ip=198.51.100.10/24
    else dev=$(cat wan-b); ip=203.0.113.10/24; fi
    test "$(nmcli -g GENERAL.CON-UUID device show "$dev")" = "$(cat "$role.profile")"
    test "$(nmcli -g IP4.ADDRESS device show "$dev")" = "$ip"
    printf '%s %s %s\n' "$role" "$dev" "$ip"
done
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
ip -j route show 198.18.128.8/32
mkey=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
for pair in 'original-networking-baseline PUBLISHED' 'original RESTORED' 'check-core REBOUND'; do
    read -r command expected <<<"$pair"
    "${mkey[@]}" "$command" >"evidence/cold-$command.raw"
    python3 -B - "$command" "$expected" <<'PY'
import json
from pathlib import Path
import sys
data = json.loads(Path(f'evidence/cold-{sys.argv[1]}.raw').read_text())
print(sys.argv[1],data['state'])
assert data['state'] == sys.argv[2], data['state']
PY
done
nft -j -a -p list table inet yofc_nm >evidence/cold-nat-table.json
python3 -B - "$boot" <<'PY'
import hashlib
import json
from pathlib import Path
import sys
boot = sys.argv[1]
root = Path('/var/lib/kura-management-nm-writer')
ledger = root / 'firewall'
before = json.loads(Path('evidence/packets-run-3/after-table.json').read_text())['nftables']
after = json.loads(Path('evidence/cold-nat-table.json').read_text())['nftables']
def shape(rows):
    return [(name,{k:v for k,v in entry.items() if k!='handle'}) for row in rows for name,entry in row.items() if name!='metainfo']
assert shape(before) == shape(after)
path = ledger/'boot-restore'/f'{boot}.receipt.json'
doc = json.loads(path.read_text())
intent = doc['intent']
nat = intent['imported']['automaticNat']
confirmed = json.loads((root/'nm'/'nat-confirmed.json').read_text())
matrix_id = Path('matrix-operation.id').read_text().strip()
receipt = root/'nm'/'history'/f'{matrix_id}.receipt.json'
expected_sha = hashlib.sha256(receipt.read_bytes()).hexdigest()
assert intent['schemaVersion']==4 and intent['bootId']==boot
assert nat['operationId']==matrix_id and nat['receiptSha256']==expected_sha and nat['nat']==confirmed['nat']
print('Restored same two-rule matrix bound to original confirmation and receipt',matrix_id,expected_sha)
PY
ledger=/var/lib/kura-management-nm-writer/firewall
sha256sum "$ledger/networking-baseline/$boot.receipt.json" "$ledger/boot-restore/$boot.receipt.json" "$ledger/boot-restore/$boot.rebind.json" >evidence/cold-epoch.sha256
cat evidence/cold-epoch.sha256
"${mkey[@]}" restore | python3 -c 'import json,sys; v=json.load(sys.stdin); print(v["state"]); assert v["state"] == "ALREADY_REBOUND"'
sha256sum -c evidence/cold-epoch.sha256
