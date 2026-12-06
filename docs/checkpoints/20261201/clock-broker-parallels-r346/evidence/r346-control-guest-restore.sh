#!/bin/bash
set -uo pipefail
cd /srv/yofc-r346
python3 -B prepare-request.py clock-r346-cfg-get-after-clock2.json request-restore.json restore
bash clock-session.sh restore request-restore.json
systemctl stop r346-ntp.service 2>&1 | tail -1; systemctl unmask --runtime systemd-timesyncd.service 2>&1 | tail -1; echo "timesyncd: $(systemctl is-enabled systemd-timesyncd.service 2>&1) (not installed on this host)"; systemctl list-units 'r346-ntp*' --no-legend | wc -l
python3 -c "
import json; d=json.load(open('clock-r346-cfg-get-after-restore.json')); c=[x for x in d['configs'] if x['pid']=='org.eclipse.kura.clock.ClockService'][0]['properties']; print('enabled after restore:', c['enabled']['value'], 'host:', c['clock.ntp.host']['value'])"
systemctl is-active kura.service NetworkManager.service systemd-timesyncd.service | paste -sd' '
echo "audit-end"
