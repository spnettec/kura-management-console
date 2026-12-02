#!/bin/bash
set -euo pipefail
b=.management-restart-20261201/nm-companion-removal-r144b
id=$(cat "$b/evidence/current.id"); d=(docker --context orbstack)
test "$("${d[@]}" inspect --format '{{.Name}} {{.State.Status}} {{len .Mounts}}' "$id")" = '/yofc-nm-remove-r144b-current running 0'
"${d[@]}" exec "$id" /usr/sbin/kura-agent-setup inspect > "$b/evidence/cold-native.json"
"${d[@]}" exec "$id" python3 -c 'import os; print(os.stat("/var/lib/kura-management-agent-runtime/system-change.lock").st_ino,os.stat("/var/lib/kura-management-nm-writer/system-change.lock").st_ino)' > "$b/evidence/cold-locks"
python3 - <<'PY'
from pathlib import Path
import json,re
e=Path('.management-restart-20261201/nm-companion-removal-r144b/evidence')
initial=(e/'current-install.log').read_text()
cold=(e/'cold-identity.log').read_text()
def inode(s):return re.search(r'^Root \d+:(\d+)$',s,re.M)[1]
def machine(s):return re.search(r'^([a-f0-9]{64})  /etc/machine-id$',s,re.M)[1]
native=json.loads((e/'cold-native.json').read_bytes())
prior=[json.loads(line) for line in initial.splitlines() if line.startswith('{') and '"rootProvisioned"' in line][0]
assert inode(initial)==inode(cold) and machine(initial)==machine(cold)
assert prior['rootProvisioned'] and native['initializationId']==prior['initializationId'] and native['readiness']=='READY'
assert (e/'cold-locks').read_text().split()==[re.search(r'original lock \d+ (\d+)',(e/('current-'+n+'.log')).read_text())[1] for n in ('runtime','writer')]
print('original setup namespace, overlay continuity, root inode, machine digest and both original lock inodes match',native['initializationId'])
PY
run() { local rc=0 name=$1; shift; "${d[@]}" exec "$id" "$@" > "$b/evidence/$name.log" 2>&1 || rc=$?; echo "$rc" > "$b/evidence/$name.exit"; tail -2 "$b/evidence/$name.log" | cut -c1-180; return "$rc"; }
run stop-boundary bash /srv/stop-boundary.sh
run journal-pending python3 -B /srv/pending.py
"${d[@]}" exec "$id" systemctl poweroff --no-block
for ((i=0;i<40;i++)); do test "$("${d[@]}" inspect --format '{{.State.Status}}' "$id")" = exited && break; sleep .5; done
test "$("${d[@]}" inspect --format '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
