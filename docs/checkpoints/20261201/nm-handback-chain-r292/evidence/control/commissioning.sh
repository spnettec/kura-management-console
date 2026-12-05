#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r292
test "$(hostname)" = yofc-nm-handback-r292-20261205
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum -c machine.sha256
cmp /proc/sys/kernel/random/boot_id boot.id
test "$(nmcli -g GENERAL.CON-UUID device show y289vlan)" = "$(cat vlan.uuid)"
test ! -e /etc/kura/network-owner-agent
test ! -e /etc/kura/firewall-owner-agent
test ! -e /var/lib/kura-management-nm-writer
test -s /var/lib/kura-legacy-firewall/rules/iptables
test -s /var/lib/kura-legacy-firewall/rules/ip6tables
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
install -d -m 700 /etc/kura-management-nm-observer
(set -C; printf '%s\n' '{"schemaVersion":1,"interfaces":["y289lan4","y289vlan","y289wan","y289edit"]}' > /etc/kura-management-nm-observer/config.json)
systemctl start kura-management-nm-observer.socket kura-management-nm-writer.socket
/usr/sbin/kura-agent-setup provision-nm-writer-root --initialization-id "$(cat initialization.id)"
test "$(stat -c '%u:%g:%a' /var/lib/kura-management-nm-writer)" = 0:0:700
test -z "$(ls -A /var/lib/kura-management-nm-writer)"
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
main=$(systemctl show -P MainPID kura.service)
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(awk '/^CapEff:/{print $2}' /proc/"$agent"/status)" = 0000000000000000
test "$(awk '/^Uid:/{print $2}' /proc/"$agent"/status)" -gt 0
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' /proc/"$agent"/status
systemctl show -p Id -p MainPID -p ActiveState kura.service kura-management-agent-v2.service NetworkManager.service
sha256sum /var/lib/kura-legacy-firewall/rules/{iptables,ip6tables}
exec python3 -B native-fence-probe.py
