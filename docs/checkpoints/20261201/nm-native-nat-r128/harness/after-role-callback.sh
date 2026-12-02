#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r128
test ! -d /var/lib/kura-management-nm-writer
test -s role-bundle.id
test -s /opt/eclipse/kura/data/r128-acceptance/role-failure.txt
sha256sum -c nat-fixture.sha256
python3 -B - <<'PY'
from pathlib import Path
from xml.etree import ElementTree

folder = Path('/opt/eclipse/kura/user/snapshots')
snapshot = max(folder.glob('snapshot_*.xml'), key=lambda item: int(item.stem.split('_')[-1]))
root = ElementTree.parse(snapshot).getroot()
props = {element.attrib.get('name'): element.findtext("{*}value") for element in root.iter()
         if element.attrib.get('name','').startswith('net.')}
lan = Path('secondary').read_text().strip()
wan_a = Path('wan').read_text().strip()
wan_b = Path('wan-b').read_text().strip()
for interface, role in ((lan,'LAN'),(wan_a,'WAN'),(wan_b,'WAN')):
    key=f'net.interface.{interface}.config.ip4.status'
    assert props.get(key) == f'netIPv4StatusEnabled{role}', (key,props.get(key))
    print(key,props[key])
key=f'net.interface.{lan}.config.nat.enabled'
assert props.get(key) == 'true', props.get(key)
print(snapshot.name, key, props[key])
PY
python3 -B gogo-role-install.py uninstall
for role in lan wan wan-b; do
    if [[ "$role" = lan ]]; then dev=$(cat secondary); else dev=$(cat "$role"); fi
    test "$(nmcli -g GENERAL.CON-UUID device show "$dev")" = "$(cat "$role.profile")"
done
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 1
for role in wan wan-b; do
    iptables -t nat -C postrouting-kura -o "$(cat "$role")" -j MASQUERADE
done
iptables -w -t nat -S postrouting-kura
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
