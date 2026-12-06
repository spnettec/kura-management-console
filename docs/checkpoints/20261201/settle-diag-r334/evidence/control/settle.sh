#!/bin/bash
# R334: reboot (Kura starts before its NM devices), bring the devices back, then poll the takeover review and
# capture every refusal with the Agent's and the native writer's journal detail.
set -uo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; id=$(cat "$e/id")
label=${1:-settle}
record() { "$r/control/record.sh" "$@"; }
record "$label-stop" orbctl stop "$id"
orbctl start "$id" >/dev/null
for i in $(seq 1 60); do orbctl run -m "$id" -u root sh -ec 'systemctl is-active --quiet kura.service' 2>/dev/null && break; sleep 3; done
record "$label-boot" orbctl run -m "$id" -u root bash -ec 'cat /proc/sys/kernel/random/boot_id; echo "y289 links at boot: $(ip -br link | grep -c y289)"; systemctl is-active kura kura-management-agent-v2 | paste -sd" "; grep -c "Could not obtain device" /var/log/kura.log'
# The slow case: let Kura run for a while on its device-less model before the devices return.
record "$label-idle" orbctl run -m "$id" -u root bash -ec 'sleep "${IDLE:-75}"; echo "idled ${IDLE:-75}s after boot"'
record "$label-relink" orbctl run -m "$id" -u root bash /srv/yofc-r334/relink-boot.sh
record "$label-poll" orbctl run -m "$id" -u root bash -ec 'cd /srv/yofc-r334; systemctl start kura-management-nm-observer.socket kura-management-nm-writer.socket; since="$(date "+%Y-%m-%d %H:%M:%S")"; pass=0; for i in $(seq 1 30); do python3 review-only.py 2>&1 | tail -1 | cut -c1-700; if python3 review-only.py 2>/dev/null | grep -q "\"result\""; then pass=1; break; fi; sleep 8; done; echo "pass=$pass at $(date +%H:%M:%S)"; echo "--- agent journal"; journalctl --no-pager --since "$since" -o cat | grep -E "handover (request|review) refused|refusal detail|native writer" | cut -c1-600 | awk "!seen[\$0]++" | head -40; echo "--- native writer journal"; journalctl --no-pager --since "$since" -u "kura-management-nm-writer@*.service" -u "kura-management-nm-observer@*.service" -o cat | grep -E "refused|FORBIDDEN|CONFLICT|UNSUPPORTED|INTERNAL|not configured" | cut -c1-600 | awk "!seen[\$0]++" | head -40; echo "--- Kura"; grep -E "Settings iface|Could not obtain device|Roll-back" /var/log/kura.log | tail -12 | cut -c1-200'
