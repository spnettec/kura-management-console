#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r304
test "$(hostname)" = yofc-gw-1
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum -c machine.sha256
true
true
test ! -e /etc/kura/network-owner-agent
test ! -e /etc/kura/firewall-owner-agent
test -z "$(ls -A /var/lib/kura-management-nm-writer 2>/dev/null | grep -v "^system-change.lock$")"
test -s /var/lib/kura-legacy-firewall/rules/iptables
test -s /var/lib/kura-legacy-firewall/rules/ip6tables
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
install -d -m 700 /etc/kura-management-nm-observer
test -e /etc/kura-management-nm-observer/config.json && mv /etc/kura-management-nm-observer/config.json /etc/kura-management-nm-observer/config.json.r304
(set -C; printf '%s\n' '{"schemaVersion":1,"interfaces":["y304lan"]' > /etc/kura-management-nm-observer/config.json)
systemctl start kura-management-nm-observer.socket kura-management-nm-writer.socket
test -e /var/lib/kura-management-nm-writer || /usr/sbin/kura-agent-setup provision-nm-writer-root --initialization-id "$(cat initialization.id)"
test "$(stat -c '%u:%g:%a' /var/lib/kura-management-nm-writer)" = 0:0:700
test -z "$(ls -A /var/lib/kura-management-nm-writer | grep -v "^system-change.lock$")"
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
main=$(systemctl show -P MainPID kura.service)
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(awk '/^CapEff:/{print $2}' /proc/"$agent"/status)" = 0000000000000000
test "$(awk '/^Uid:/{print $2}' /proc/"$agent"/status)" -gt 0
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' /proc/"$agent"/status
systemctl show -p Id -p MainPID -p ActiveState kura.service kura-management-agent-v2.service NetworkManager.service
sha256sum /var/lib/kura-legacy-firewall/rules/{iptables,ip6tables}
exec python3 -B native-fence-probe.py
