#!/bin/bash
set -euo pipefail
umask 077
cd /srv/r142
test "$(hostname)" = yofc-nm-broker-r142-20261203
test "$(stat -c %d:%i /)" = 191:11723402
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = d2e6ea88758058915bf65305897f29de4fcf6c2c4788f0797448963daee06ecc
test "$(dpkg-query -W -f '${db:Status-Abbrev}' kura-management-nm-observer)" = 'iU '
dpkg --configure kura-management-nm-observer
test "$(dpkg-query -W -f '${db:Status-Abbrev}' kura-management-nm-observer)" = 'ii '
test -z "$(dpkg --audit)"
python3 -B probe.py configured
systemctl enable --now kura-management-nm-observer.socket kura-management-nm-writer.socket kura-management-nm-firewall-boot.service
python3 -B probe.py re-enabled
install -m644 probe.py /tmp/r142-probe.py
runuser -u nobody -- python3 -B /tmp/r142-probe.py unprivileged
systemctl show kura-management-nm-writer.socket -p ActiveState -p NAccepted -p SocketMode -p SocketGroup
systemctl show kura-management-nm-firewall-boot.service -p ConditionResult -p Conditions -p ActiveState
nmcli -t -f DEVICE,TYPE,STATE device
test ! -e /etc/kura/firewall-owner-agent
dpkg --purge kura-management-nm-observer
python3 -B probe.py purged
if dpkg-query -W -f '${db:Status-Status}\n' kura-management-nm-observer; then exit 3; fi
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent)"
systemctl is-active kura-management-agent-v2 NetworkManager
printf 'final audit clean, observer purged from installed state, services active\n'
