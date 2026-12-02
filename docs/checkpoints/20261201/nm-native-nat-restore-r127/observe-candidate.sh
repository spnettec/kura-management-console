#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r124
bash r127/retained-identities.sh "$1" "$2"
boot="$1"
expected_elf="$3"
printf '%s  %s\n' "$expected_elf" /usr/bin/yofc-management-agent | sha256sum -c
for attempt in $(seq 1 40); do
    if systemctl is-active --quiet NetworkManager.service && systemctl is-active --quiet kura-management-agent-v2.service &&
       test "$(systemctl show -P MainPID kura.service)" -gt 1; then break; fi
    sleep 1
 done
for service in kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service NetworkManager.service kura-management-agent-v2.service kura.service kura-management-nm-writer.socket; do
    systemctl show "$service" -p Id -p ActiveState -p SubState -p Result -p MainPID -p ExecMainStartTimestampMonotonic -p ExecMainStatus
 done
journalctl -q -b -u kura-networking-shared-firewall-boot.service -u kura-management-nm-firewall-boot.service -u kura.service --no-pager | tail -28
main=$(systemctl show -P MainPID kura.service)
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
test "$main" -gt 1 && test "$agent" -gt 1
test "$(basename "$(readlink "/proc/$main/exe")")" = java
test "$(readlink "/proc/$main/fd/9")" = /run/kura-key-service/writers/lease.lock
printf '%s  /proc/%s/exe\n' "$expected_elf" "$agent" | sha256sum -c
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
test "$(awk '/^CapEff:/{print $2}' "/proc/$agent/status")" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' "/proc/$agent/status")" = 1
mkey=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${mkey[@]}" original-networking-baseline
"${mkey[@]}" original
"${mkey[@]}" check-core
"${mkey[@]}" check-core | grep -F '"state":"REBOUND"'
primary=$(cat primary)
lan=$(cat secondary)
wan=$(cat wan)
test "$(nmcli -g GENERAL.CON-UUID device show "$lan")" = "$(cat lan.profile)"
test "$(nmcli -g GENERAL.CON-UUID device show "$wan")" = "$(cat wan.profile)"
test "$(nmcli -g IP4.ADDRESS device show "$lan")" = 192.0.2.12/24
test "$(nmcli -g IP4.ADDRESS device show "$wan")" = 198.51.100.10/24
printf 'Original LAN .12 and WAN .10 profiles are active, IPv4 forwarding '
cat /proc/sys/net/ipv4/ip_forward
nft -j -a -p list table inet yofc_nm >r127/owned-current.json
python3 -B - <<'PY'
import json
from pathlib import Path
before = json.loads(Path('evidence/nat-live/confirm-settled.json').read_text())['nftables']
after = json.loads(Path('r127/owned-current.json').read_text())['nftables']
def shape(rows):
    return [(name,{k:v for k,v in entry.items() if k!='handle'}) for row in rows for name,entry in row.items() if name!='metainfo']
assert shape(before) == shape(after)
print('Exact original NAT table semantics restored', flush=True)
PY
ledger=/var/lib/kura-management-nm-writer/firewall
sha256sum "$ledger/networking-baseline/$boot.receipt.json" "$ledger/boot-restore/$boot.receipt.json" "$ledger/boot-restore/$boot.rebind.json" >r127/cold-receipts.sha256
python3 -B r127/netfilter-witness.py | tee r127/kernel-before-repeat.json
"${mkey[@]}" restore
python3 -B r127/netfilter-witness.py | tee r127/kernel-after-repeat.json
python3 -B - <<'PY'
import json
from pathlib import Path
before, after = [json.loads(Path('r127/kernel-'+label+'-repeat.json').read_text()) for label in ('before','after')]
for value in (before,after):
    value.pop('rawSha256')
assert before == after
print('Repeated restore did not change the actual kernel generation or canonical state', flush=True)
PY
sha256sum -c r127/cold-receipts.sha256
