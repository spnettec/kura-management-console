#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-startup-r116-20261202
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884735
test "$(cat /proc/sys/kernel/random/boot_id)" = 67aa983f-9686-4df3-8824-a2e571b3a426
cd /srv/yofc-r116
test "$(cat operation.id)" = 6dbbe339-b320-46b9-9d92-8b30a1d98325
test "$(systemctl show -P MainPID kura.service)" = 1570
test ! -e /var/lib/kura-management-nm-writer/nm/transaction.json
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
nm=$(systemctl show -P MainPID NetworkManager.service)
systemctl stop kura.service
test "$(systemctl show -P MainPID kura.service)" = 0
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = "$agent"
test "$(systemctl show -P MainPID NetworkManager.service)" = "$nm"
python3 -B - <<'PY'
import json, subprocess
from pathlib import Path
from time import sleep
source=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source,'typed writer helpers','exec'))
for _ in range(12):
    status=local('agent.status',None)['result']
    if not status.get('kuraAvailable',False):
        break
    sleep(1)
assert status.get('agentAvailable') and not status.get('kuraAvailable'), status
print('Stopped Core and Agent still available',not status['kuraAvailable'],status['agentAvailable'],flush=True)
for label,method,payload in (
    ('stopped broker review','network.nm.writer.review',{'handoverOperationId':HANDOVER}),
    ('stopped source','network.nm.writer.execute',{'handoverOperationId':HANDOVER,'command':{'action':'source'}}),
):
    reply=local(method, payload)
    assert 'error' in reply, (label, reply.get('result',{}).get('ownership'))
    print(label,reply['error'],flush=True)
parent=json.loads(Path('prepare.raw').read_text())['result']
assert parent['operationId']==HANDOVER
argv=['/usr/sbin/runuser','--user','root','--group','kura-management','--',
      '/usr/bin/yofc-management-agent','native-nm-startup',HANDOVER,'original']
read=subprocess.run(argv,input=json.dumps({'confirmationToken':parent['confirmationToken']}),text=True,capture_output=True,timeout=20)
assert read.returncode==0, read.stderr
result=json.loads(read.stdout)
assert result['operationId']==HANDOVER and result['state']=='COMMITTED' and result['startup']['state']=='STARTUP_VERIFIED'
print('Stopped original journal',result['state'],result['startup']['state'],flush=True)
primary_unchanged()
PY
test ! -e /var/lib/kura-management-nm-writer/nm/transaction.json
test "$(sha256sum "/var/lib/kura-management-nm-writer/nm-ownership/$(cat operation.id).lease.json" | awk '{print $1}')" = e610bdf1ae4cdc3e3877aece9a797f81f1939617122f1154beb56b9385d8abf3
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
test "$(nmcli -g ipv4.addresses connection show r116-paired-source)" = 192.0.2.13/24
printf 'No pending transaction, checkpoints zero, original lease and persistent NM address retained\n'
