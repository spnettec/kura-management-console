#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r122-20261202
cd /srv/yofc-r122
root=/var/lib/kura-management-nm-writer
boot=$(cat /proc/sys/kernel/random/boot_id)
set -x
test "$boot" = 224987c0-e64f-49e8-9779-3629c0731a72
test ! -e "$root/nm/transaction.json"
test "$boot" != "$1"
test "$boot" != "${8:-}"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(stat -c '%d:%i' /)" = "$3"
test "$(stat -c '%d:%i' "$root")" = "$4"
test "$(cat operation.id)" = "$5"
test "$(sha256sum "$root/nm-ownership/$5.lease.json" | cut -d ' ' -f1)" = "$6"
test "$(cat "$root"/nm/history/*.receipt.json | sha256sum | cut -d ' ' -f1)" = "$7"
printf 'cold-boot %s original-operation %s writer-root %s\n' "$boot" "$5" "$4"
printf 'Original lease, receipt, machine and both Roots match\n'
for attempt in $(seq 1 55); do
    if systemctl is-active --quiet NetworkManager.service && test "$(systemctl show -P Result kura.service)" != success; then
        break
    fi
    if test "$(systemctl show -P MainPID kura.service)" -gt 1; then break; fi
    sleep 1
done
for service in kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service NetworkManager.service kura-management-agent-v2.service kura.service; do
    systemctl show "$service" -p Id -p ActiveState -p SubState -p Result -p MainPID -p ExecCondition -p ExecMainStartTimestampMonotonic -p ExecMainStatus
done
journalctl -q -b -u kura-networking-shared-firewall-boot.service -u kura-management-nm-firewall-boot.service -u kura.service --no-pager
action=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${action[@]}" original-networking-baseline | tee evidence/cold-baseline.json
"${action[@]}" original | tee evidence/cold-restore.json
find "$root/firewall" -maxdepth 2 -name pending.json -printf 'Pending retained %P\n'
nft -j list ruleset | python3 -c 'import json,sys; rows=json.load(sys.stdin)["nftables"]; print({name:sum(name in r for r in rows) for name in ("table","chain","rule")})'
printf 'Persistent saved profile and currently active connection\n'
nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show r122-paired-source
nmcli -g GENERAL.CON-UUID,IP4.ADDRESS device show "$(cat secondary)"
systemctl is-active --quiet kura-networking-shared-firewall-boot.service
systemctl is-active --quiet kura-management-nm-firewall-boot.service
baseline=$(systemctl show -P ExecMainStartTimestampMonotonic kura-networking-shared-firewall-boot.service)
overlay=$(systemctl show -P ExecMainStartTimestampMonotonic kura-management-nm-firewall-boot.service)
nm=$(systemctl show -P ExecMainStartTimestampMonotonic NetworkManager.service)
[[ "$baseline" -lt "$overlay" && "$overlay" -lt "$nm" ]]
test -s "$root/firewall/boot-restore/$boot.rebind.json"
main=$(systemctl show -P MainPID kura.service)
test "$main" -gt 1
test "$(basename "$(readlink "/proc/$main/exe")")" = java
test "$(readlink "/proc/$main/fd/9")" = /run/kura-key-service/writers/lease.lock
"${action[@]}" check-core
set +x
python3 -B - "$boot" <<'PYPROBE'
from pathlib import Path
import sys
from time import sleep

source = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source, 'typed writer helpers', 'exec'))
path = Path('evidence')
baseline = json.loads((path / 'cold-baseline.json').read_text())
restored = json.loads((path / 'cold-restore.json').read_text())
assert baseline['state'] == 'PUBLISHED' and baseline['bootId'] == sys.argv[1]
assert restored['state'] == 'RESTORED' and restored['originalBootId'] == sys.argv[1]
for _ in range(40):
    try:
        agent = local('agent.status', None).get('result', {})
        if agent.get('agentAvailable') and agent.get('kuraAvailable'):
            break
    except OSError:
        pass
    sleep(1)
else:
    raise AssertionError('Core did not register with the actual Agent')
assert local('remote.status', None)['result']['enabled'] is False
review = local('network.nm.writer.review', {'handoverOperationId': HANDOVER})
assert review.get('result',{}).get('ownership') == 'CURRENT_CORE_VERIFIED', review
print('Current Registry, original paired lease and bridge verified', flush=True)
profile_uuid = output('nmcli', '-g', 'connection.uuid', 'connection', 'show', PROFILE)
profile = output('nmcli', '-g', 'GENERAL.CON-UUID', 'device', 'show', SECONDARY)
primary_unchanged()
assert output('nmcli', '-g', 'ipv4.addresses', 'connection', 'show', PROFILE) == '192.0.2.13/24'
if profile != profile_uuid:
    print('Original secondary profile is retained but another connection is active', flush=True)
    raise SystemExit(21)
verify('192.0.2.13', 0)
trial('cold-successor', '192.0.2.14', 'rollback', 'ROLLED_BACK', '192.0.2.13')
assert not (ROOT / 'nm/transaction.json').exists()
PYPROBE
