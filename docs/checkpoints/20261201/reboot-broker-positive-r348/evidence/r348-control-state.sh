#!/bin/bash
# Read-back used before and after the reboot.
set -uo pipefail
label=${1:-state}; cd /srv/yofc-r348
echo "[$label] boot=$(cat /proc/sys/kernel/random/boot_id) kura=$(systemctl is-active kura.service) https=$(curl -k -s -o /dev/null -w '%{http_code}' --max-time 5 https://127.0.0.1/ || true) uptime=$(cut -d' ' -f1 /proc/uptime)s"
echo "watchdog device: $(ls -l /dev/watchdog 2>&1 | head -1)"
echo "broker units: $(systemctl show -p ActiveState -p SubState kura-reboot-broker.socket kura-reboot-broker.service | paste -sd' ')"
echo "broker unit identity: $(systemctl show kura-reboot-broker.service -p User -p CapabilityBoundingSet -p AmbientCapabilities -p NoNewPrivileges | paste -sd' ')"
echo "broker caps: $(systemctl show kura-reboot-broker.service -p CapabilityBoundingSet --value)"
p=$(systemctl show -p MainPID --value kura.service); test "$p" -gt 1 && echo "Main pid=$p CapEff=$(awk '/^CapEff:/{print $2}' /proc/$p/status) CapBnd=$(awk '/^CapBnd:/{print $2}' /proc/$p/status) NoNewPrivs=$(awk '/^NoNewPrivs:/{print $2}' /proc/$p/status)"
echo "broker state dir:"; find /var/lib/kura-reboot-broker -maxdepth 3 -printf '%M %u:%g %s %p\n' 2>&1 | sort | head -30
echo "reboot cause file: $(cat /opt/eclipse/kura/data/kura-reboot-cause 2>&1 | head -c 200)"
echo "loaded snapshot: $(grep 'Loading init configurations from' /var/log/kura.log | tail -1 | grep -oE 'from: [0-9]+')"
echo "Kura log (watchdog/reboot):"; grep -iE "watchdog|reboot" /var/log/kura.log | tail -8 | cut -c1-230
echo "journal (broker):"; journalctl -b --no-pager -u kura-reboot-broker.service -u kura-reboot-broker.socket -u r348-guard.service | tail -10 | cut -c1-230
echo "broker records:"
for f in $(find /var/lib/kura-reboot-broker -type f -name '*.json' 2>/dev/null | sort); do printf '%s ' "${f#/var/lib/kura-reboot-broker/}"; cat "$f" 2>/dev/null | cut -c1-600; echo; done
echo "snapshots: $(ls /opt/eclipse/kura/user/snapshots | grep -c 'snapshot_.*xml$') newest=$(ls /opt/eclipse/kura/user/snapshots | grep 'snapshot_.*xml$' | tail -1)"
