#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r120-20261202
cd /srv/yofc-r120
root=/var/lib/kura-management-nm-writer
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" != "$1"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(stat -c '%d:%i' /)" = "$3"
test "$(stat -c '%d:%i' "$root")" = "$4"
test "$(cat operation.id)" = "$5"
test "$(sha256sum "$root/nm-ownership/$5.lease.json" | cut -d ' ' -f1)" = "$6"
test "$(cat "$root"/nm/history/*.receipt.json | sha256sum | cut -d ' ' -f1)" = "$7"
printf 'cold-boot %s original-operation %s writer-root %s\n' "$boot" "$5" "$4"
printf 'Original lease, receipt, machine and both Roots match\n'
for attempt in $(seq 1 35); do
    if systemctl is-active --quiet NetworkManager.service kura-management-agent-v2.service &&
       journalctl -q -b -u kura.service --no-pager | grep -cF 'Core native NM startup refused' >/dev/null; then break; fi
    sleep 1
done
for service in kura-management-nm-firewall-boot.service NetworkManager.service kura-management-agent-v2.service kura.service; do
    systemctl show "$service" -p Id -p ActiveState -p SubState -p Result -p MainPID -p ExecCondition -p ExecMainStartTimestampMonotonic -p ExecMainStatus
done
journalctl -q -b -u kura-management-nm-firewall-boot.service -u kura.service --no-pager
test "$(systemctl show -P ExecMainStatus kura-management-nm-firewall-boot.service)" = 1
systemctl is-active --quiet NetworkManager.service
systemctl is-active --quiet kura-management-agent-v2.service
test "$(systemctl show -P MainPID kura.service)" = 0
test "$(systemctl show -P ExecMainStartTimestampMonotonic kura.service)" = 0
test "$(systemctl show -P Result kura.service)" = exec-condition
systemctl show -P ExecCondition kura.service | grep -E 'kura_nm_boot_condition.py[^}]*status=1'
test ! -e "$root/firewall/boot-restore"
test ! -e "$root/nm/transaction.json"
action=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${action[@]}" original
set +e
"${action[@]}" check-core
gate=$?
set -e
printf 'Independent check-core exit %s\n' "$gate"
test "$gate" = 1
nft -j list ruleset | python3 -c 'import json,sys; rows=json.load(sys.stdin)["nftables"]; print("Kernel rules",sum("rule" in item for item in rows)); assert not any("table" in item for item in rows)'
python3 -B - <<'PYPROBE'
from pathlib import Path
from time import sleep
source = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source, 'typed writer helpers', 'exec'))
for _ in range(15):
    try:
        agent = local('agent.status', None)['result']
        break
    except (OSError, KeyError):
        sleep(1)
else:
    raise AssertionError('native Agent socket did not answer')
assert agent['agentAvailable'] and not agent['kuraAvailable'], agent
assert local('remote.status', None)['result']['enabled'] is False
for action, method, params in [
    ('review', 'network.nm.writer.review', {'handoverOperationId': HANDOVER}),
    ('source', 'network.nm.writer.execute', {'handoverOperationId': HANDOVER, 'command': {'action': 'source'}}),
]:
    reply = local(method, params)
    assert reply == {'error': 'UNSUPPORTED'}, (action, reply)
    print('Cold broker', action, reply['error'])
print('Agent available, Kura unavailable, remote OFF')
primary_unchanged()
PYPROBE
printf 'Core JVM startup not dispatched after independent baseline refusal\n'
