#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r121-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r121
secondary=$(cat secondary)
primary=$(cat primary)
test "$secondary" != "$primary"
test "$(cat "/sys/class/net/$secondary/address")" = "$2"
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
root=/var/lib/kura-management-nm-writer
test -s "$root/firewall/boot-restore/$1.rebind.json"
sha256sum -c "$3"
test ! -e "$root/nm/transaction.json"
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
permission=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${permission[@]}" check-core
main=$(systemctl show -P MainPID kura.service)
test "$main" -gt 1
profile=$(nmcli -g connection.uuid connection show r121-paired-source)
uuid=$(nmcli -g GENERAL.CON-UUID device show "$secondary")
test "$uuid" != "$profile"
test "$(nmcli -g ipv4.never-default connection show uuid "$profile")" = yes
test "$(nmcli -g ipv4.addresses connection show uuid "$profile")" = 192.0.2.13/24
nmcli --wait 25 connection up uuid "$profile" ifname "$secondary"
test "$(nmcli -g GENERAL.CON-UUID device show "$secondary")" = "$profile"
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
printf 'Activated original retained profile with the formal NetworkManager entrypoint\n'
python3 -B - <<'PYPROBE'
from pathlib import Path

source = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source, 'typed writer helpers', 'exec'))
review = local('network.nm.writer.review', {'handoverOperationId': HANDOVER})
assert review.get('result', {}).get('ownership') == 'CURRENT_CORE_VERIFIED', review
profile_uuid = output('nmcli', '-g', 'connection.uuid', 'connection', 'show', PROFILE)
verify('192.0.2.13', 0)
trial('cold-successor', '192.0.2.14', 'rollback', 'ROLLED_BACK', '192.0.2.13')
assert not (ROOT / 'nm/transaction.json').exists()
PYPROBE
sha256sum -c "$3"
test "$(systemctl show -P MainPID kura.service)" = "$main"
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
"${permission[@]}" original-networking-baseline
"${permission[@]}" original
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
