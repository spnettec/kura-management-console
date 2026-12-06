#!/bin/bash
# Evidence from the boot in which the reboot was requested, plus the first moments of the new boot.
set -uo pipefail
echo "== previous boot id: $(journalctl -b -1 -o short-precise --no-pager -n 1 2>/dev/null | wc -l) lines; list-boots"; journalctl --list-boots --no-pager | tail -4
echo "== Kura log around the request"; grep -nE "Watchdog|RebootCause|reboot" /var/log/kura.log | grep -v "Registering\|Merging\|Seeding\|metatype\|non factory" | tail -14 | cut -c1-250
echo "== broker journal, previous boot"; journalctl -b -1 --no-pager -o short-precise -u kura-reboot-broker.service -u kura-reboot-broker.socket | tail -10 | cut -c1-250
echo "== last lines of the previous boot (system shutdown)"; journalctl -b -1 --no-pager -o short-precise -n 40 | grep -iE "reboot|shutdown|Stopping Kura|kura.service|Reached target|systemd-shutdown" | tail -10 | cut -c1-220
echo "== previous boot: the reboot target"; journalctl -b -1 --no-pager | grep -E "reboot.target|Starting Reboot|systemd-logind.*reboot|Received SIGINT|PF_EXIT|kexec|soft-reboot" | tail -6 | cut -c1-220
echo "== new boot: guard and Kura start"; journalctl -b --no-pager -o short-precise -u r348-guard.service -u kura.service | grep -E "guard|Started|Starting Kura" | head -6 | cut -c1-220
echo "== reboot cause file"; cat -A /opt/eclipse/kura/data/kura-reboot-cause | head -4
echo "== snapshots"; ls -la --time-style=full-iso /opt/eclipse/kura/user/snapshots | cut -c1-140
echo "== uptime of the guest kernel now: $(cut -d' ' -f1 /proc/uptime)s"
