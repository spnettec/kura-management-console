#!/bin/bash
set -euo pipefail
umask 077
stage=$1
root=$2
machine=$3
job=$4
[[ "$job" =~ ^212[0-9]{11}$ ]]
test "$(stat -c %d:%i /)" = "$root"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$machine"
test "$(hostname)" = yofc-system-update-result-r212-20261203
safe=/srv/yofc-r212
cd "$safe"
app=/opt/eclipse/kura
work=$app/data/system-update-r212
action=$app/data/persistance/verification
metadata=$app/data/persistance/r212-update-1.0.sh_persistance
snapshot=$(cat "$work/snapshot.id")
id=$(cat publication-id)
snapshot_path=$app/user/snapshots/snapshot_$snapshot.xml
registry=$app/framework/sibling-install-order
prov=$app/siblings/deployment/4s/org.eclipse.kura.core.deployment-2.0.0-SNAPSHOT.jar
approve=/opt/eclipse/kura-deployment-approvals/$job
source "$safe/check-main.sh"
printf 'stage=%s Root=%s job=%s publication=%s snapshot=%s\n' "$stage" "$root" "$job" "$id" "$snapshot"

capture() {
    local file
    while IFS= read -r file; do
        stat -c '%n %d:%i %h %u:%g %a %s %y' "$file"
        sha256sum "$file"
    done < originals.files
}
unchanged() {
    capture > "$stage.originals"
    cmp initial.originals "$stage.originals"
    printf '%s original files unchanged\n' "$(wc -l < originals.files)"
}
agent() {
    systemctl is-active kura-management-agent-v2 NetworkManager kura-key-recovery
    local request
    request=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$request" | tee "$stage.agent"
    python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["state"] == "APPLIED" and r["currentReadiness"]=="READY"' "$stage.agent"
}
no_verifier() {
    test ! -e "$work/verify.witness"
    test ! -e "$action/.execution-$id-verify.sh.claim"
    test ! -e "$action/.execution-$id-verify.sh.success"
}
check_witness() {
    local item=$1 who=$2 witness="$work/$1.witness" record
    test "$(awk '/^PPid:/{print $2}' "$witness")" = "$who"
    test "$(awk '/^Uid:/{print $2}' "$witness")" = "$(id -u kurad)"
    test "$(awk '/^CapEff:/{print $2}' "$witness")" = 0000000000000000
    test "$(awk '/^NoNewPrivs:/{print $2}' "$witness")" = 1
    for record in claim success; do
        printf '%s\n%s\n' "$id" "$job" | cmp - "$action/.execution-$id-$item.sh.$record"
        sha256sum "$action/.execution-$id-$item.sh.$record"
    done
    cat "$witness"
}
stop_main() {
    systemctl stop kura
    test "$(systemctl show -p MainPID --value kura)" = 0
}
running_ready() {
    for i in {1..60}; do
        test ! -s "$work/configuration-error" || { cat "$work/configuration-error"; return 49; }
        test ! -s "$work/ready" || break
        sleep 1
    done
    cat "$work/ready"
    grep -Fx "Snapshot=$snapshot" "$work/ready"
}
case "$stage" in
capture)
    check_main
    test ! -e initial.originals
    for i in {1..25}; do
        test ! -f "$action/.execution-$id-update.sh.success" || break
        sleep 1
    done
    check_witness update "$p"
    no_verifier
    test "$(sed -n 's/^notification.publisher.endpoint=//p' "$metadata")" = yofc-r212-cloud
    grep -E '^(publisherpid|notification.publisher.endpoint|client.id|requester.client.id|job.id)=' "$metadata"
    printf '%s\n' "$p" > initial.pid
    sha256sum -c committed.sha256
    cat "$work/ready"
    cp "$registry" initial.registry
    sed '/^deployment$/d' "$registry" > other-siblings
    printf '%s\n' "$metadata" "$snapshot_path" "$work/update.witness" "$approve/"{authority,update.sh,verify.sh} \
        "$action/.execution-$id-update.sh."{claim,success} /etc/kura/credentials/kura_encryption_key \
        /var/lib/kura-management-agent-admin/initialization.json > originals.files
    cut -d' ' -f3- committed.sha256 >> originals.files
    capture > initial.originals
    cat initial.originals
    busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId > original.dbus
    agent
    ;;
purge)
    test "$(dpkg-query -W -f='${Status}' kura-deployment)" = 'install ok installed'
    test ! -e purge.attempt
    test -f initial.originals
    no_verifier
    stop_main
    touch purge.attempt
    code=0
    dpkg --purge kura-deployment > purge.log 2>&1 || code=$?
    cat purge.log
    printf 'actual dpkg purge=%s\n' "$code"
    dpkg-query -W -f='${Status}\n' kura-deployment || :
    test "$code" = 0
    test ! -e "$prov"
    test ! -e /var/lib/dpkg/info/kura-deployment.postrm
    test -z "$(dpkg --audit)"
    cmp "$registry" other-siblings
    unchanged
    no_verifier
    mv "$work/ready" "$work/ready-before-purge"
    install -o kurad -g kurad -m 0600 /dev/null "$work/deployment-absent"
    agent
    ;;
absent)
    test ! -e "$prov"
    ! dpkg-query -W -f='${db:Status-Status}' kura-deployment 2>/dev/null | grep -Fxq installed
    busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId > cold.dbus
    ! cmp -s cold.dbus original.dbus
    cat original.dbus cold.dbus
    check_main
    running_ready
    grep -Fx 'Configuration=persisted-deployment-absent' "$work/ready"
    no_verifier
    unchanged
    cmp "$registry" other-siblings
    agent
    ;;
reinstall)
    test -e "$work/deployment-absent"
    test ! -e reinstall.attempt
    no_verifier
    stop_main
    touch reinstall.attempt
    mv "$work/deployment-absent" "$work/deployment-absent-confirmed"
    mv "$work/ready" "$work/ready-while-absent"
    printf '%s\n' '5cbe0fd76bdff133b1c6702129846a78334171709ca49f33d82c6478a7902c24  deployment.deb' | sha256sum -c -
    code=0
    dpkg -i deployment.deb > reinstall.log 2>&1 || code=$?
    cat reinstall.log
    printf 'actual dpkg reinstall=%s\n' "$code"
    test "$code" = 0
    test "$(dpkg-query -W -f='${Status}' kura-deployment)" = 'install ok installed'
    test -z "$(dpkg --audit)"
    test "$(grep -Fxc deployment "$registry")" = 1
    sed '/^deployment$/d' "$registry" | cmp - other-siblings
    unchanged
    systemctl start kura
    ;;
terminal)
    check_main
    running_ready
    grep -Fx 'Configuration=persisted' "$work/ready"
    for i in {1..30}; do
        test ! -f "$action/.execution-$id-verify.sh.success" || break
        sleep 1
    done
    check_witness update "$(cat initial.pid)"
    check_witness verify "$p"
    test "$p" != "$(cat initial.pid)"
    unchanged
    sha256sum "$action/.execution-$id-verify.sh."{claim,success} "$work/verify.witness"
    agent
    ;;
*) exit 2;;
esac
