#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/maintenance-stop-r92"
e="$b/evidence"
id=$(awk '/^ID:/{print $2}' "$e/gateway-id.txt")
test "$(orbctl info "$id" | awk '/^Name:/{print $2}')" = yofc-maintenance-stop-r92-20261202
test "$(cat "$e/browser.exit")" = 0
orc() { orbctl run -m "$id" -u root -w / "$@"; }
orc /bin/bash -se -- "$(sed -n '1p' "$e/guest-root.txt")" "$(sed -n '2p' "$e/guest-root.txt")" "$(sed -n '3p' "$e/guest-root.txt")" <<'GUEST'
set -euo pipefail
umask 077
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
cd /srv/yofc-r92
test ! -e lost-stop.id
cat /proc/sys/kernel/random/uuid > lost-stop.id
operation=$(cat lost-stop.id)
initialization=$(cat init.id)
installer=/usr/lib/kura-management-console/installer.py
run() { /usr/bin/python3 "$installer" "$@"; }
run agent-maintenance-state > lost-stop-reviewed.json
review=$(python3 -c 'import json; v=json.load(open("lost-stop-reviewed.json")); assert v["canStop"] and v["active"] is None; print(v["reviewSha256"])')
rc=0
/usr/bin/python3 - "$operation" "$initialization" "$review" <<'PY' || rc=$?
import os
import sys
sys.path.insert(0, '/usr/lib/kura-management-console')
import installer
from agent_maintenance import AgentMaintenance

operation, initialization, review = sys.argv[1:]
command = AgentMaintenance.command

def lose_stop_reply(controller, action, units):
    assert action == 'stop'
    original = controller.store.journal(operation)
    assert original['stopIntent']['units'] == units and 'stopReceipt' not in original
    assert command(controller, action, units)
    assert controller.stopped(controller.agent.services())
    print('Real systemd stop returned 0; exiting before the receipt can be written', flush=True)
    os._exit(75)

AgentMaintenance.command = lose_stop_reply
sys.argv = ['installer.py','agent-maintenance-stop','--operation',operation,
            '--initialization',initialization,'--review',review]
installer.main()
PY
printf 'interrupted helper exit %s\n' "$rc"
test "$rc" = 75
journal="/var/lib/yofc-gateway-maintenance/operations/$operation.json"
sha256sum "$journal" > lost-stop-original.sha256
args=(--operation "$operation" --initialization "$initialization")
run agent-maintenance-status "${args[@]}" > lost-stop-status.json
run agent-maintenance-activate "${args[@]}" > lost-stop-activate.json
run agent-maintenance-stop "${args[@]}" --review "$review" > lost-stop-repeat.json
cmp lost-stop-status.json lost-stop-activate.json
cmp lost-stop-status.json lost-stop-repeat.json
python3 - "$operation" "$journal" <<'PY'
import json, sys
operation, journal = sys.argv[1:]
with open('lost-stop-status.json') as f:
    result = json.load(f)
assert result['state'] == 'UNKNOWN' and result['currentStopped'] and result['operationId'] == operation
with open(journal) as f:
    stored = json.load(f)
assert set(stored) == {'schemaVersion', 'operationId', 'stopIntent'}
print(json.dumps(result))
PY
new=$(cat /proc/sys/kernel/random/uuid)
rc=0
run agent-maintenance-stop --operation "$new" --initialization "$initialization" --review "$review" || rc=$?
printf 'alternate stop exit %s\n' "$rc"
test "$rc" = 1
test ! -e "/var/lib/yofc-gateway-maintenance/operations/$new.json"
rc=0
run agent-authorize --operation "$new" --initialization "$initialization" --maintenance "$operation" || rc=$?
printf 'unknown stop authorization exit %s\n' "$rc"
test "$rc" = 1
sha256sum --strict -c lost-stop-original.sha256
GUEST
orc cat /srv/yofc-r92/lost-stop-status.json >"$e/unknown.json"
bash "$b/control/snapshot.sh" unknown
