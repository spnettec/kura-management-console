#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r210
test "$(hostname)" = yofc-wires-direct-purge-r210-20261203
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum --status -c machine.sha256

pkg=kura-wires
app=/opt/eclipse/kura
registry=$app/framework/sibling-install-order
lock=$registry.lock
provider=$app/plugins/4s/org.eclipse.kura.script.provider-1.0.0-SNAPSHOT.jar
tools=$app/siblings/wires/4s/org.eclipse.kura.wire.script.tools-3.0.0-SNAPSHOT.jar
probe=$app/data/r210-observer
admin=/var/lib/kura-management-agent-admin
format='${Status}'

phase=$1
printf 'phase=%s Root=%s\n' "$phase" "$(cat root)"
dbus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
agent() {
    systemctl is-active kura-management-agent-v2 NetworkManager kura-key-recovery
    local pid
    pid=$(systemctl show -p MainPID --value kura-management-agent-v2)
    test "$pid" -gt 1
    test "$(awk '/^Uid:/{print $2}' "/proc/$pid/status")" -gt 0
    grep -Eq '^CapEff:[[:space:]]+0000000000000000$' "/proc/$pid/status"
    grep -Eq '^NoNewPrivs:[[:space:]]+1$' "/proc/$pid/status"
    systemctl show -p MainPID -p InvocationID kura-management-agent-v2
    awk '/^(Uid|CapEff|NoNewPrivs):/{print}' "/proc/$pid/status"
    local id
    id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > status.json
    python3 - <<'PY'
import json
from pathlib import Path
d = json.loads(Path('status.json').read_bytes())
assert d['currentReadiness'] == 'READY' and d['state'] == 'APPLIED'
print(json.dumps({k: d[k] for k in ('currentReadiness','state','requestId')}, sort_keys=True))
PY
}

originals() {
    local file
    while IFS= read -r file; do
        stat -c '%n %d:%i %h %u:%g %a %s %y' "$file"
        sha256sum "$file"
    done < retained.files
}
prove_originals() {
    originals > "$phase.retained"
    cmp seed.retained "$phase.retained"
    printf '%s original records unchanged\n' "$(wc -l < retained.files)"
    dpkg-query -S "$(readlink -f "$provider")"
}
state() {
    dpkg-query -W -f='Wires=${Status} ${Version}\n' "$pkg" || :
    printf 'Registry='
    paste -sd, "$registry"
    printf 'Audit:\n'
    dpkg --audit
    systemctl show -p MainPID -p InvocationID -p ActiveState kura
}
stop_main() {
    systemctl stop kura
    test "$(systemctl show -p MainPID --value kura)" = 0
    test "$(systemctl show -p ActiveState --value kura)" = inactive
}
assert_purged() {
    test "$(dpkg-query -W -f="$format" "$pkg" 2>/dev/null || true)" != 'install ok installed'
    test ! -e "$tools"
    test ! -e "/var/lib/dpkg/info/$pkg.list"
    test ! -e "/var/lib/dpkg/info/$pkg.postrm"
    test -z "$(dpkg --audit)"
    cmp "$registry" other-siblings
}
case "$phase" in
baseline)
    test -f "$probe/qualified.passed"
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test "$(grep -Fxc wires "$registry")" = 1
    test -z "$(dpkg --audit)"
    test ! -e seed.retained
    cp "$registry" installed-registry
    sed '/^wires$/d' "$registry" > other-siblings
    snap=$(cat "$probe/snapshot-id-qualified")
    printf '%s\n' "$provider" "$probe/snapshot-id-qualified" "$probe/qualified.receipt" \
        "$app/user/snapshots/snapshot_$snap.xml" /etc/kura/credentials/kura_encryption_key \
        "$admin/initialization.json" "$admin/kura-peer-current.json" "$admin/material-current.json" \
        "$admin/kura-remote-switch-current.json" /var/lib/kura-management-agent-runtime/remote-management.json \
        > retained.files
    originals > seed.retained
    cat seed.retained
    sha256sum "$tools" /var/lib/dpkg/info/kura-wires.postrm
    cmp /var/lib/dpkg/info/kura-wires.postrm <(dpkg-deb --ctrl-tarfile wires.deb | tar -xOf - ./postrm)
    test "$(dpkg-deb -f wires.deb Version)" = "$(dpkg-query -W -f='${Version}' "$pkg")"
    dpkg-deb -f core.deb Package Version Architecture Provides
    dpkg-deb -f wires.deb Package Version Architecture Pre-Depends
    state
    agent
    ;;
interrupt)
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test ! -e purge-attempted
    stop_main
    systemd-run --unit=r210-wires-registry-lock -- /bin/sh -ec \
        'exec 9< /opt/eclipse/kura/framework/sibling-install-order.lock; flock -x 9; touch /run/r210-lock-held; exec sleep 90'
    trap 'systemctl stop r210-wires-registry-lock' EXIT
    for attempt in {1..40}; do test ! -e /run/r210-lock-held || break; sleep .2; done
    test -f /run/r210-lock-held
    lock_rc=0
    flock -nx "$lock" true || lock_rc=$?
    test "$lock_rc" = 1
    touch purge-attempted
    rc=0
    dpkg --purge "$pkg" > interrupt.dpkg 2>&1 || rc=$?
    cat interrupt.dpkg
    printf 'installed-direct-purge-held-lock=%s\n' "$rc"
    state
    test "$rc" = 1
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'
    test ! -e "$tools"
    cmp "$registry" installed-registry
    prove_originals
    agent
    ;;
restart-before-resume)
    test -f purge-attempted
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'
    test ! -e /run/r210-lock-held
    dbus > dbus.cold
    ! cmp -s dbus.original dbus.cold
    cat dbus.original dbus.cold
    cmp "$registry" installed-registry
    prove_originals
    state
    agent
    ;;
resume)
    test -f purge-attempted
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'
    test ! -e purge-resume-attempted
    stop_main
    touch purge-resume-attempted
    rc=0
    dpkg --purge "$pkg" > resume.dpkg 2>&1 || rc=$?
    cat resume.dpkg
    printf 'same-root-dpkg-purge-resume=%s\n' "$rc"
    test "$rc" = 0
    assert_purged
    prove_originals
    state
    systemctl start kura
    agent
    ;;
reinstall)
    test -f "$probe/absent.passed"
    assert_purged
    test ! -e reinstall-attempted
    printf '55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706  wires.deb\n' | sha256sum --status -c -
    stop_main
    touch reinstall-attempted
    rc=0
    dpkg -i wires.deb > reinstall.dpkg 2>&1 || rc=$?
    cat reinstall.dpkg
    printf 'same-root-original-dpkg-install=%s\n' "$rc"
    test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test -z "$(dpkg --audit)"
    test "$(grep -Fxc wires "$registry")" = 1
    sed '/^wires$/d' "$registry" | cmp - other-siblings
    prove_originals
    state
    systemctl start kura
    agent
    ;;
final)
    test -f "$probe/restored.passed"
    prove_originals
    state
    agent
    ;;
*) exit 2;;
esac
