#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-commissioning-r108-20261202
cd /srv/yofc-r108
root=/var/lib/kura-management-nm-writer
test ! -e "$root"
test ! -e /var/lib/kura-management-agent/nm-ownership
test ! -e /etc/kura/network-owner-agent
test ! -e /etc/kura/firewall-owner-agent
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
primary=$(cat primary)
secondary=$(cat secondary)
test "$primary" != "$secondary"
route() { ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json; }
route
nmcli connection add type ethernet ifname "$secondary" con-name r108-paired-source connection.autoconnect no \
    ipv4.method manual ipv4.addresses 192.0.2.10/24 ipv4.never-default yes \
    ipv4.ignore-auto-dns yes ipv4.ignore-auto-routes yes ipv6.method disabled
nmcli -w 20 connection up id r108-paired-source ifname "$secondary"
route
install -d -m700 /etc/kura-management-nm-observer
printf '{"schemaVersion":1,"interfaces":["%s"]}\n' "$secondary" >/etc/kura-management-nm-observer/config.json
systemctl start kura-management-nm-observer.socket
wrong=$(cat /proc/sys/kernel/random/uuid)
rc=0
kura-agent-setup provision-nm-writer-root --initialization-id "$wrong" > wrong-provision.raw 2>&1 || rc=$?
printf 'wrong-initialization-exit %s\n' "$rc"
test "$rc" != 0 && test ! -e "$root"
kura-agent-setup provision-nm-writer-root --initialization-id "$(cat initialization.id)"
test "$(stat -c '%u:%g:%a' "$root")" = 0:0:700
test -z "$(ls -A "$root")"
systemctl show -p Id -p MainPID -p ActiveState kura.service kura-management-agent-v2.service NetworkManager.service
readlink /proc/"$(systemctl show -P MainPID kura.service)"/fd/9
python3 -B commissioning-probe.py
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
test ! -e /etc/kura/network-owner-agent
test ! -e /etc/kura/firewall-owner-agent
if test -e "$root/nm-template/transaction.json"; then
    sha256sum "$root/nm-template/transaction.json"
    python3 -c 'import sys,json;x=json.load(open(sys.argv[1]));print({k:x[k] for k in ("operationId","phase")})' "$root/nm-template/transaction.json"
else
    printf 'template-journal absent\n'
fi
if test -e "$root/nm-ownership/transaction.json"; then
    sha256sum "$root/nm-ownership/transaction.json"
else
    printf 'ownership-journal absent\n'
fi
/usr/bin/yofc-management-agent inspect-native-nm-writer-maintenance
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
command -v nft
dpkg-query -W kura-management-agent kura-management-nm-observer nftables network-manager
