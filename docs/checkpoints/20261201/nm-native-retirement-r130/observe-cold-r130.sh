#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r130
test "$(hostname)" = yofc-nm-native-retirement-r130-20261202
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = "$1"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$2"
test "$(stat -c '%d:%i' /)" = "$3"
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = "$4"
test "$5" = active || test "$5" = retired
sha256sum --strict -c evidence/cold-original.sha256
for i in $(seq 1 45); do
    if systemctl is-active --quiet NetworkManager.service && systemctl is-active --quiet kura-management-agent-v2.service &&
       { test "$5" = retired || test "$(systemctl show -P MainPID kura.service)" -gt 1; }; then break; fi
    sleep 1
done
systemctl show -p Id -p ActiveState -p Result -p MainPID -p ExecMainStartTimestampMonotonic \
    kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service \
    NetworkManager.service kura-management-agent-v2.service kura.service
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 1
for role in lan wan wan-b; do
    case "$role" in lan) dev=$(cat secondary); ip=192.0.2.12/24;; wan) dev=$(cat wan); ip=198.51.100.10/24;; wan-b) dev=$(cat wan-b); ip=203.0.113.10/24;; esac
    test "$(nmcli -g GENERAL.CON-UUID device show "$dev")" = "$(cat "$role.profile")"
    test "$(nmcli -g IP4.ADDRESS device show "$dev")" = "$ip"
    printf '%s %s %s\n' "$role" "$dev" "$ip"
done
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
mkey=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
for pair in 'original-networking-baseline PUBLISHED' 'original RESTORED'; do
    read -r action expected <<<"$pair"
    "${mkey[@]}" "$action" | python3 -c 'import json,sys; v=json.load(sys.stdin); print(sys.argv[1],v["state"]); assert v["state"]==sys.argv[2]' "$action" "$expected"
done
nft -j -a -p list table inet yofc_nm >"evidence/$5-cold-matrix.json"
python3 -B - "$5" <<'PY'
from pathlib import Path
import json,sys
def shape(file):
    rows=json.loads(Path(file).read_text())['nftables']
    return [(kind,{key:val for key,val in row.items() if key!='handle'}) for obj in rows for kind,row in obj.items() if kind!='metainfo']
assert shape(f'evidence/{sys.argv[1]}-cold-matrix.json') == shape('evidence/live-matrix.json')
print('Same confirmed two-rule NAT policy restored')
PY
if test "$5" = active; then
    "${mkey[@]}" check-core | python3 -c 'import json,sys; v=json.load(sys.stdin); print(v["state"]); assert v["state"]=="REBOUND"'
    test "$(readlink "/proc/$(systemctl show -P MainPID kura.service)/fd/9")" = /run/kura-key-service/writers/lease.lock
    exit 0
fi
test "$(systemctl show -P MainPID kura.service)" = 0
test "$(systemctl show -P Result kura.service)" = exec-condition
rc=0
"${mkey[@]}" check-core >evidence/retired-cold-core.raw 2>&1 || rc=$?
test "$rc" = 1
grep -F 'native ownership retired' evidence/retired-cold-core.raw
sha256sum --strict -c evidence/retirement-source.sha256
python3 -B - <<'PY'
from pathlib import Path
from hashlib import sha256
import json,subprocess
parent=json.loads(Path('prepare.raw').read_text())['result']
command=['/usr/sbin/runuser','--user','root','--group','kura-management','--',
         '/usr/bin/yofc-management-agent','native-nm-startup',parent['operationId'],'retirement-original']
view=subprocess.check_output(command,input=json.dumps({'confirmationToken':parent['confirmationToken']}),text=True)
assert view==Path('evidence/retirement-decision.json').read_text()
doc=json.loads(view)
stored=Path('/var/lib/kura-management-nm-writer/nm-ownership/retirement.json')
assert doc['retirementSha256']==sha256(stored.read_bytes()).hexdigest()
print('Cold retirement original identical',doc['operationId'],doc['retirementSha256'])
PY
