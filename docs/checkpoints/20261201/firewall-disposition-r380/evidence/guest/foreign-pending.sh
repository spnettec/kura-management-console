#!/bin/bash
# R380 guest (Root): the state R342 found, made at will. The last completed restore record of this gateway is
# written again as pending.json under a new operation id and the boot id of another boot: the same Root, tools and
# inputs, interrupted on another boot. Nothing else is touched.
set -euo pipefail
d=/var/lib/kura-legacy-firewall/boot-restore
test ! -e "$d/pending.json"
last=$(ls -t "$d"/*.json | grep -v closed-fallback | head -1)
test -n "$last"
python3 - "$last" "$d/pending.json" <<'EOF_PEND'
import json, os, sys, uuid
record = json.load(open(sys.argv[1]))
print('completed record', sys.argv[1].split('/')[-1], 'keys', sorted(record), 'completed', sorted(record.get('completed', {})))
pending = json.loads(json.dumps(record))
pending['operationId'] = str(uuid.uuid4())
pending['binding']['bootId'] = str(uuid.uuid4())
pending['completed'] = {}
pending['issued'] = None
if 'nativeForwarding' in pending:
    pending['nativeForwarding'] = None
fd = os.open(sys.argv[2], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    json.dump(pending, stream, sort_keys=True)
EOF_PEND
chown root:root "$d/pending.json"; chmod 0600 "$d/pending.json"
sync; ls -la "$d/pending.json"
echo "pending.json: schema/operationId/bootId $(python3 -c "import json; p=json.load(open('$d/pending.json')); print(p['schema'], p['operationId'], p['binding']['bootId'])"); this boot $(cat /proc/sys/kernel/random/boot_id)"
