#!/bin/bash
# After the reboot: switch the watchdog off through the product REST, take a snapshot, remove the guard flag.
set -uo pipefail
cd /srv/yofc-r348
bash session.sh off
python3 -B request.py read-off.json request-disarm.json false
bash session.sh disarm request-disarm.json
python3 -B request.py read-disarm.json /dev/null false >/dev/null
python3 - <<'PY'
import json
d=json.load(open('read-disarm.json')); c=[x for x in d['configs'] if x['pid']=='org.eclipse.kura.watchdog.WatchdogService'][0]['properties']
print('after disarm:', {k: c[k]['value'] for k in ('enabled','failOnUnavailableDevice')})
PY
b=$(bash session.sh snapshot 2>&1 | tail -1); echo "snapshot request status: $b"
curl -sk -X POST -b rest-cookie-snapshot -H "$(cat rest-xsrf-header-snapshot)" https://127.0.0.1/services/configuration/v2/snapshots/_write -o write-snapshot.json -w 'snapshot _write %{http_code}\n'; cat write-snapshot.json; echo
rm -f guard.flag; systemctl disable r348-guard.service >/dev/null 2>&1; echo "guard flag removed, guard unit $(systemctl is-enabled r348-guard.service 2>&1)"
bash state.sh disarmed
