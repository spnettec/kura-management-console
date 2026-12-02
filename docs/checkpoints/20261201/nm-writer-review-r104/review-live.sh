#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-writer-review-r104-20261202
cd /srv/yofc-r104
writer=kura-management-nm-writer.socket
observe=kura-management-nm-observer.socket
test "$(dpkg --print-architecture)" = arm64
test ! -e /opt/eclipse/kura
test ! -e /var/lib/kura-management-agent/nm-ownership
test "$(systemctl is-enabled "$writer" || :)" = disabled
test "$(systemctl is-enabled "$observe" || :)" = disabled
test ! -e /run/kura-management-nm-writer.sock
python3 -B writer-probe.py absent
nm_pid=$(systemctl show -P MainPID NetworkManager.service)
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
primary=$(cat primary)
secondary=$(cat secondary)
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
ip -j address show dev "$secondary" > evidence/secondary-before.json
systemctl start "$writer"
test ! -e /run/kura-management-nm-observer.sock
stat -c 'writer socket %U:%G %a %F' /run/kura-management-nm-writer.sock
systemctl show -p FragmentPath,DropInPaths "$writer"
python3 -B writer-probe.py review
python3 -B writer-probe.py contention
python3 -B writer-probe.py direct
install -m755 writer-probe.py /run/r104-writer-probe.py
runuser -u kura-management-agent -- python3 -B /run/r104-writer-probe.py direct
test "$(systemctl show -P MainPID NetworkManager.service)" = "$nm_pid"
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = "$agent"
test ! -e /var/lib/kura-management-agent/nm-ownership
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
ip -j address show dev "$secondary" | cmp - evidence/secondary-before.json
stat -c 'agent lock %U:%G %a %F %i' /var/lib/kura-management-agent-runtime/system-change.lock
dpkg --remove kura-management-nm-observer
test ! -e /run/kura-management-nm-writer.sock
test ! -e /run/kura-management-nm-observer.sock
python3 -B writer-probe.py absent
apt-get install -y ./observer.deb
test ! -e /run/kura-management-nm-writer.sock
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = "$agent"
