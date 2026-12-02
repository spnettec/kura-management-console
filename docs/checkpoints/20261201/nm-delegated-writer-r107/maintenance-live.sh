#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-delegated-writer-r107-20261202
cd /srv/yofc-r107
root=/var/lib/kura-management-nm-writer
native=/var/lib/kura-management-agent-runtime
install=/usr/lib/kura-management-console/installer.py
run() { python3 "$install" "$@"; }
nm=org.freedesktop.NetworkManager
state() {
  systemctl show -p Id -p MainPID -p ActiveState NetworkManager.service kura.service kura-management-agent-v2.service
  busctl --system get-property "$nm" /org/freedesktop/NetworkManager "$nm" Checkpoints
  ip -j route show dev "$(cat primary)"
  sha256sum "$native/results.sqlite" "$native/remote-management.json"
}
test ! -e "$root"
test ! -e "$native/nm"
test ! -e /var/lib/yofc-gateway-maintenance
state >before.raw
/usr/bin/yofc-management-agent inspect-native-nm-writer-maintenance > writer-clean.json
python3 -B delegated-probe.py > denied.json
run agent-maintenance-state > clean.json
operation=$(python3 -c 'import json,uuid; j=json.load(open("fixture/transaction.json")); op=j["operationId"]; assert j["state"]=="PREPARED" and str(uuid.UUID(op))==op; print(op)')
printf '%s\n' "$operation" >fixture.id
install -d -o root -g root -m700 "$root" "$root/nm" "$root/nm/intents"
install -m600 -o root -g root /dev/null "$root/system-change.lock"
install -m600 -o root -g root fixture/transaction.json "$root/nm/"
install -m600 -o root -g root "fixture/intents/$operation.json" "$root/nm/intents/"
sha256sum "$root/nm/transaction.json" "$root/nm/intents/$operation.json" > fixture.sha256
/usr/bin/yofc-management-agent inspect-native-nm-writer-maintenance > writer-pending.json
run agent-maintenance-state > pending.json
python3 - <<'PY'
import json
clean=json.load(open("clean.json"))
pending=json.load(open("pending.json"))
assert clean["canStop"] and clean["active"] is None, clean
assert not pending["canStop"] and pending["active"] is None, pending
assert clean["review"]["transactions"]["networkManager"]=="ABSENT"
assert pending["review"]["transactions"]["networkManager"]=="PENDING"
assert pending["review"]["transactions"]["nmOwnership"]=="ABSENT"
assert clean["review"]["remoteEnabled"] is False and pending["review"]["remoteEnabled"] is False
assert pending["review"]["executions"]==clean["review"]["executions"]=={}
assert clean["reviewSha256"]!=pending["reviewSha256"]
assert json.load(open("writer-clean.json"))=={"networkManager":"ABSENT","nmOwnership":"ABSENT"}
assert json.load(open("writer-pending.json"))=={"networkManager":"PENDING","nmOwnership":"ABSENT"}
token=json.load(open("fixture/transaction.json"))["token"]
assert token and token not in open("pending.json").read()
PY
for observed in clean pending; do
    fingerprint=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]+".json"))["reviewSha256"])' "$observed")
    attempt=$(cat /proc/sys/kernel/random/uuid)
    rc=0
    run agent-maintenance-stop --operation "$attempt" --initialization "$(cat initialization.id)" --review "$fingerprint" || rc=$?
    printf '%s\t%s\t%s\n' "$observed" "$rc" "$attempt" >> refused.tsv
    test "$rc" = 1
    test ! -e "/var/lib/yofc-gateway-maintenance/operations/$attempt.json"
done
state >after.raw
cmp before.raw after.raw
test "$(run agent-maintenance-active)" = null
sha256sum --strict -c fixture.sha256
test ! -e "$native/nm"
test ! -e "$root/nm-ownership"
printf 'Stable Main and Agent PIDs, routes, checkpoints, original database, remote decision and fixture hashes.\n'
