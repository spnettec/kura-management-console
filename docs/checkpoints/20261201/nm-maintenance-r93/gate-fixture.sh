#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/nm-maintenance-r93"
e="$b/evidence"
id=$(awk '/^ID:/{print $2}' "$e/gateway-id.txt")
test "$(orbctl info "$id" | awk '/^Name:/{print $2}')" = yofc-nm-maintenance-r93-20261202
test "$(cat "$e/gateway-install.exit" "$e/cockpit-install.exit" "$e/rust-nm-test.exit")" = $'0\n0\n0'
orc() { orbctl run -m "$id" -u root -w / "$@"; }
fixture="$b/private/nm-canonical"
test -f "$fixture/transaction.json"
orc /bin/sh -ec 'install -d -m700 -o 0 -g 0 /srv/yofc-r93/nm-fixture'
COPYFILE_DISABLE=1 tar -cf - -C "$fixture" transaction.json intents | orc tar -xf - -C /srv/yofc-r93/nm-fixture
orc /bin/bash -se -- "$(sed -n '1p' "$e/guest-root.txt")" "$(sed -n '2p' "$e/guest-root.txt")" "$(sed -n '3p' "$e/guest-root.txt")" <<'GUEST'
set -euo pipefail
umask 077
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$3"
cd /srv/yofc-r93
root=/var/lib/kura-management-agent-runtime
install=/usr/lib/kura-management-console/installer.py
run() { python3 "$install" "$@"; }
capture() {
    for unit in NetworkManager.service kura.service kura-management-agent-v2.service; do
        systemctl is-active "$unit"
        systemctl show -p Id -p MainPID -p UnitFileState "$unit"
    done
    nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device status
    nmcli -t -f UUID,TYPE,DEVICE connection show --active
    ip -j route show default
    sha256sum "$root/results.sqlite" "$root/remote-management.json"
}
capture > r93-before.txt
run agent-maintenance-state > r93-clean.json
test ! -e "$root/nm"
test ! -e "$root/nm-template"
test ! -e "$root/nm-ownership"
test ! -e /var/lib/yofc-gateway-maintenance
owner=$(stat -c '%u' "$root")
group=$(stat -c '%g' "$root")
mkdir -m700 "$root/.r93-nm-input"
operation=$(python3 -c 'import json,uuid; doc=json.load(open("nm-fixture/transaction.json")); assert doc["state"]=="PREPARED"; op=doc["operationId"]; assert op==str(uuid.UUID(op)) and uuid.UUID(op).int; print(op)')
printf '%s\n' "$operation" > r93-fixture.id
test "$(sha256sum "nm-fixture/intents/$operation.json" | cut -d' ' -f1)" = "$(python3 -c 'import json; print(json.load(open("nm-fixture/transaction.json"))["intentSha256"])')"
install -d -m700 -o "$owner" -g "$group" "$root/.r93-nm-input/intents"
chown "$owner:$group" "$root/.r93-nm-input"
install -m600 -o "$owner" -g "$group" nm-fixture/transaction.json "$root/.r93-nm-input/"
install -m600 -o "$owner" -g "$group" "nm-fixture/intents/$operation.json" "$root/.r93-nm-input/intents/"
if ! test -e "$root/system-change.lock"; then
    install -m600 -o "$owner" -g "$group" /dev/null "$root/system-change.lock"
fi
test "$(stat -c '%u:%g %a %h %s' "$root/system-change.lock")" = "$owner:$group 600 1 0"
flock -x "$root/system-change.lock" mv -T "$root/.r93-nm-input" "$root/nm"
sha256sum "$root/nm/transaction.json" "$root/nm/intents/$operation.json" > r93-fixture.sha256
run agent-maintenance-state > r93-pending.json
python3 - <<'PY'
import json
clean = json.load(open('r93-clean.json'))
pending = json.load(open('r93-pending.json'))
assert clean['canStop'] and clean['active'] is None
assert not pending['canStop'] and pending['active'] is None
assert pending['review']['executions'] == clean['review']['executions'] == {}
assert pending['review']['transactions']['networkManager'] == 'PENDING'
assert pending['review']['transactions']['nmOwnership'] == 'ABSENT'
assert clean['review']['transactions']['networkManager'] == 'ABSENT'
assert clean['reviewSha256'] != pending['reviewSha256']
token = json.load(open('nm-fixture/transaction.json'))['token']
assert token and token not in open('r93-pending.json').read()
PY
for observed in clean pending; do
    fingerprint=$(python3 -c 'import json,sys; print(json.load(open("r93-"+sys.argv[1]+".json"))["reviewSha256"])' "$observed")
    attempt=$(cat /proc/sys/kernel/random/uuid)
    rc=0
    run agent-maintenance-stop --operation "$attempt" --initialization "$(cat init.id)" --review "$fingerprint" || rc=$?
    printf '%s\t%s\t%s\n' "$observed" "$rc" "$attempt" >> r93-refused.tsv
    test "$rc" = 1
    test ! -e "/var/lib/yofc-gateway-maintenance/operations/$attempt.json"
done
capture > r93-after.txt
cmp r93-before.txt r93-after.txt
test "$(run agent-maintenance-active)" = null
sha256sum --strict -c r93-fixture.sha256
GUEST
for file in before.txt after.txt clean.json pending.json fixture.sha256 fixture.id refused.tsv; do
    orc cat "/srv/yofc-r93/r93-$file" > "$e/$file"
done
