#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r118-20261202
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" != "$1"
printf 'cold-boot %s\n' "$boot"
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = "$2"
test "$(stat -c %d:%i /)" = "$3"
root=/var/lib/kura-management-nm-writer
test "$(stat -c %d:%i "$root")" = "$4"
cd /srv/yofc-r118
test "$(cat operation.id)" = "$5"
test "$(sha256sum "$root/nm-ownership/$5.lease.json" | awk '{print $1}')" = "$6"
test -z "$(dpkg --audit)"
systemctl show kura-management-nm-firewall-boot.service NetworkManager.service kura.service kura-management-agent-v2.service \
  -p Id -p ActiveState -p SubState -p Result -p ExecMainStatus -p MainPID -p ActiveEnterTimestampMonotonic -p ExecMainStartTimestampMonotonic
journalctl -b -u kura-management-nm-firewall-boot.service -n 26 --no-pager
/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot original
nft -j -p list ruleset | python3 -c 'import json,sys; xs=json.load(sys.stdin)["nftables"]; print("Current nft counts", {name:sum(name in x for x in xs) for name in ("table","chain","rule")})'
nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show r118-paired-source
read -r primary < primary
read -r secondary < secondary
nmcli -g GENERAL.CON-UUID,IP4.ADDRESS device show "$secondary"
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
test ! -e "$root/nm/transaction.json"
test "$(sha256sum "$root"/nm/history/*.receipt.json | awk '{print $1}')" = "$7"
test "$(systemctl show -P ActiveState kura-management-nm-firewall-boot.service)" = active
test "$(systemctl show -P ExecMainStatus kura-management-nm-firewall-boot.service)" = 0
restored=$(systemctl show -P ActiveEnterTimestampMonotonic kura-management-nm-firewall-boot.service)
test "$restored" -gt 0
test "$restored" -lt "$(systemctl show -P ExecMainStartTimestampMonotonic NetworkManager.service)"
test "$restored" -lt "$(systemctl show -P ExecMainStartTimestampMonotonic kura.service)"
test -f "$root/firewall/boot-restore/$boot.receipt.json"
test -f "$root/firewall/boot-restore/$boot.rebind.json"
test ! -e "$root/firewall/boot-restore/pending.json"
sha256sum "$root/firewall/boot-restore/$boot.receipt.json" "$root/firewall/boot-restore/$boot.rebind.json"
python3 -B - <<'PY'
from pathlib import Path
from time import sleep
source=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source,'typed writer helpers','exec'))
for _ in range(30):
    try:
        status=local('agent.status',None).get('result',{})
        if status.get('kuraAvailable') and status.get('agentAvailable'):
            break
    except (FileNotFoundError,ConnectionRefusedError): pass
    sleep(1)
assert status['kuraAvailable'] and status['agentAvailable']
assert local('remote.status',None)['result']['enabled'] is False
print('Cold JVM registered and Agent remote OFF',flush=True)
review=local('network.nm.writer.review',{'handoverOperationId':HANDOVER})
assert review.get('result',{}).get('ownership')=='CURRENT_CORE_VERIFIED',review
print('Cold broker owner CURRENT_CORE_VERIFIED',flush=True)
profile_uuid=output("nmcli","-g","connection.uuid","connection","show",PROFILE)
verify('192.0.2.13',0)
trial('cold-write','192.0.2.15','rollback','ROLLED_BACK','192.0.2.13')
PY
