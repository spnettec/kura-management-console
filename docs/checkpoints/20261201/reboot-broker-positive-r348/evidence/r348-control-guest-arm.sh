#!/bin/bash
# Arm the watchdog: enabled + fail on the unavailable device. Keep a pre-experiment snapshot and install the boot guard first.
set -euo pipefail
cd /srv/yofc-r348
bash session.sh read
python3 -B request.py read-read.json request-arm.json true
newest=$(ls /opt/eclipse/kura/user/snapshots | grep 'snapshot_.*xml$' | tail -1)
cp "/opt/eclipse/kura/user/snapshots/$newest" pre-experiment.xml
echo "/opt/eclipse/kura/user/snapshots/$newest" > guard.flag
bash guard.sh.install
python3 - <<'PY'
import xml.etree.ElementTree as ET
r=ET.parse('pre-experiment.xml').getroot(); ns=r.tag.split('}')[0]+'}'
c=next((c for c in r.iter(ns+'configuration') if c.get('pid')=='org.eclipse.kura.watchdog.WatchdogService'), None)
print('watchdog in the pre-experiment snapshot:', 'absent' if c is None else {p.get('name'): [v.text for v in p] for p in c.iter(ns+'property') if p.get('encrypted')=='false'})
PY
ls -la guard.flag pre-experiment.xml; systemctl is-enabled r348-guard.service
bash state.sh armed
bash session.sh watchdog request-arm.json
echo "armed-at $(date -u +%FT%TZ)"
