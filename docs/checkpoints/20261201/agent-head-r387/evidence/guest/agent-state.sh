#!/bin/bash
# R387 guest: the agent's own state in this boot (read-only).
echo "boot $(cat /proc/sys/kernel/random/boot_id) $(stat -c 'Root %d:%i' /) kura $(systemctl is-active kura) agent $(systemctl is-active kura-management-agent-v2)"
systemctl show -p NRestarts -p ExecMainStatus -p Result -p ActiveState -p SubState -p ActiveEnterTimestamp kura-management-agent-v2 | paste -sd' '
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\\n' kura-core kura-networking kura-management-agent 2>&1
echo "--- journal of the agent unit in this boot (tail):"
journalctl -b -u kura-management-agent-v2 --no-pager -o short-precise | grep -v "^--" | cut -c1-260 | tail -8
echo "--- networking drop-in: $(test -e /usr/lib/systemd/system/kura.service.d/kura-networking.conf && echo present || echo absent); removal proof: $(test -e /run/kura-native-peer/networking-removal.json && echo present || echo absent)"
echo "--- agent local control socket: $(test -e /run/kura-management-agent-runtime/control.sock && echo present || echo absent)"
