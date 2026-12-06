#!/bin/bash
set -uo pipefail
cd /srv/yofc-r346
echo "== clock environment"; uname -r; echo "virt=$(systemd-detect-virt)"; ls -l /dev/rtc0 2>&1 || true
systemctl is-enabled systemd-timesyncd.service chrony.service 2>&1 | paste -sd' '; systemctl is-active systemd-timesyncd.service chrony.service 2>&1 | paste -sd' '
timedatectl | grep -E "synchronized|NTP service|Time zone"
systemctl show -p ActiveState -p SubState kura-clock-control.socket kura-clock-broker.service 2>&1 | paste -sd' '
echo "PID1 CapBnd: $(systemctl show -p CapabilityBoundingSet --value init.scope | cut -c1-40)"
echo "== broker unit"; systemctl cat kura-clock-broker.service | grep -E "^(User|Group|SupplementaryGroups|CapabilityBoundingSet|AmbientCapabilities|NoNewPrivileges|ExecStart)=" 
echo "== Main"; p=$(systemctl show -p MainPID --value kura.service); echo "Main pid=$p CapEff=$(awk '/^CapEff:/{print $2}' /proc/$p/status) NoNewPrivs=$(awk '/^NoNewPrivs:/{print $2}' /proc/$p/status)"
echo "== broker state dir"; systemctl show -p StateDirectory -p RuntimeDirectory -p CacheDirectory kura-clock-broker.service | paste -sd' '; ls -la /var/lib/kura-clock 2>/dev/null | head -8
bash clock-session.sh before
