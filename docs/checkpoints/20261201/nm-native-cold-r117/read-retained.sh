#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-startup-r116-20261202
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884735
test "$(cat /proc/sys/kernel/random/boot_id)" = 67aa983f-9686-4df3-8824-a2e571b3a426
cd /srv/yofc-r116
test "$(cat operation.id)" = 6dbbe339-b320-46b9-9d92-8b30a1d98325
root=/var/lib/kura-management-nm-writer
test ! -e "$root/nm/transaction.json"
test ! -e /var/lib/kura-management-agent/nm-ownership
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = 0
core=$(systemctl show -P MainPID kura.service)
test "$core" -gt 1
test "$(readlink "/proc/$core/fd/9")" = /run/kura-key-service/writers/lease.lock
test "$(basename "$(readlink "/proc/$core/exe")")" = java
tr '\0' '\n' <"/proc/$core/cmdline" | grep -Fx '@/etc/kura-startup/nm-owner.jvm.args'
printf 'Cold Main %s holds Kura writer FD9\n' "$core"
read -r primary < primary
read -r secondary < secondary
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
printf 'Original primary route exact\n'
printf 'Persistent UUID and address\n'
nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show r116-paired-source
printf 'Current secondary location\n'
nmcli -g GENERAL.NM-MANAGED,GENERAL.STATE,IP4.ADDRESS device show "$secondary"
busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints
printf 'Physical netns '; stat -Lc '%d:%i' /proc/self/ns/net
nft -j -p list ruleset | python3 -c 'import json,sys; xs=json.load(sys.stdin)["nftables"]; print("Current nft counts", {name: sum(name in x for x in xs) for name in ("table","chain","rule")}); print("Native replacement comments",sum("yofc-nm" in str(x.get("rule",{}).get("comment","")) for x in xs))'
python3 -B - <<'PY'
import hashlib,json,subprocess
from pathlib import Path
root=Path('/var/lib/kura-management-nm-writer')
op=Path('operation.id').read_text().strip()
original=json.loads(Path('prepare.raw').read_text())['result']
assert original['operationId']==op
argv=['/usr/sbin/runuser','--user','root','--group','kura-management','--',
      '/usr/bin/yofc-management-agent','native-nm-startup',op,'original']
read=subprocess.run(argv,input=json.dumps({'confirmationToken':original['confirmationToken']}),text=True,capture_output=True,timeout=20)
assert read.returncode==0, read.stderr
v=json.loads(read.stdout)
assert v['operationId']==op and v['state']=='COMMITTED'
assert v['startup']['state']=='STARTUP_VERIFIED' and v['nativeTransfer']['state']=='APPLIED' and v['initialization']['state']=='COMMITTED'
print('Historical original readback',v['state'],v['startup']['state'],v['nativeTransfer']['state'],v['initialization']['state'])
def hashfile(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert hashfile(root/'nm-ownership'/f'{op}.lease.json')=='e610bdf1ae4cdc3e3877aece9a797f81f1939617122f1154beb56b9385d8abf3'
print('Same lease SHA-256',hashfile(root/'nm-ownership'/f'{op}.lease.json'))
for label,expected in (('restore','ROLLED_BACK'),('retain','COMMITTED'),('expiry','ROLLED_BACK')):
    opid=json.loads(Path(f'broker-{label}-prepare.raw').read_text())['result']['operationId']
    base=root/'nm/history'
    j=base/f'{opid}.journal.json'
    o=json.loads(j.read_bytes())
    receipt=hashfile(base/f'{opid}.receipt.json')
    assert o['operationId']==opid and o['state']==expected and o['terminalReceiptSha256']==receipt
    assert o['intentSha256']==hashfile(base/f'{opid}.intent.json')
    print(label,opid,expected,hashfile(j),receipt)
for path in ['/etc/kura/network-owner-agent','/etc/kura/firewall-owner-agent',
             '/opt/eclipse/kura/framework/network-owner-agent','/opt/eclipse/kura/framework/firewall-owner-agent']:
    item=Path(path)
    assert not item.is_symlink()
    print('Original marker',path,item.stat().st_ino,hashfile(item))
PY
