#!/bin/bash
# R356 guest (derived from R355). Two rounds per package on the release set:
#   A. install interruption: clean purge -> dpkg -i while the registry lock is held (postinst -> addon install
#      script -> flock -w 30 times out) -> install ok half-configured -> same-Root cold boot -> dpkg --configure.
#   B. unpacked: clean purge -> dpkg --unpack -> cold boot -> dpkg --configure -> in-place downgrade
#      (install the retained successor, then the release package again).
set -euo pipefail
umask 077
cd /srv/yofc-r356e
test "$(hostname)" = yofc-component-artemis-r356e-20261207
test "$(stat -c '%i' /)" = "$(cut -d: -f2 "$PWD/root")"   # same Root inode; the device number is host mount numbering
sha256sum --status -c machine.sha256

pkg=$1; name=$2; phase=$3; role=${4:-$name}; run=${5:-}   # run: suffix for a redone round, so old markers cannot block it
app=/opt/eclipse/kura
registry=$app/framework/sibling-install-order
lock=$registry.lock
dir=$app/siblings/$name
work="$PWD/$pkg${run:+-$run}"
old="$PWD/$role.deb"; new="$PWD/$role-r356.deb"
format='${Status}'

dbus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
agent() {
    systemctl is-active kura-management-agent-v2 NetworkManager kura-key-recovery
    local pid
    pid=$(systemctl show -p MainPID --value kura-management-agent-v2)
    test "$pid" -gt 1
    test "$(awk '/^Uid:/{print $2}' "/proc/$pid/status")" -gt 0
    grep -Eq '^CapEff:[[:space:]]+0000000000000000$' "/proc/$pid/status"
    grep -Eq '^NoNewPrivs:[[:space:]]+1$' "/proc/$pid/status"
    local id
    id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > "$work/status-$phase.json"
    python3 - "$work/status-$phase.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
assert d['currentReadiness'] == 'READY' and d['state'] == 'APPLIED', d
print('Agent', d['state'], d['currentReadiness'])
PY
}
originals() {
    sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml /etc/kura/credentials/kura_encryption_key \
        /var/lib/kura-management-agent-admin/*.json /var/lib/kura-management-agent-runtime/remote-management.json
}
payload() { dpkg -L "$pkg" | while IFS= read -r f; do if test -L "$f"; then printf 'LINK %s -> %s\n' "$f" "$(readlink "$f")"; elif test -f "$f"; then sha256sum "$f"; fi; done | sort; }
state() {
    dpkg-query -W -f="$pkg \${Status} \${Version}\n" "$pkg" 2>&1 || :
    printf 'Registry='; paste -sd, "$registry"
    printf 'Audit-rows=%s\n' "$(dpkg --audit | grep -c . || true)"
    systemctl show -p ActiveState -p MainPID kura | paste -sd' '
}
stop_main() {
    systemctl stop kura
    test "$(systemctl show -p MainPID --value kura)" = 0
    test "$(systemctl show -p ActiveState --value kura)" = inactive
}
prove() { originals > "$work/$phase.retained"; cmp "$work/seed.retained" "$work/$phase.retained" && printf '%s: original records unchanged\n' "$phase"; }
deferred() { journalctl -b --no-pager -u kura.service | grep -c "Debian sibling '$name' is not configured; deferring its bundles" || true; }
wait_deferred() { local n; for attempt in $(seq 1 90); do n=$(deferred); test "$n" -ge 1 && return 0; sleep 1; done; return 1; }
unconfigured() { case "$(dpkg-query -W -f="$format" "$pkg")" in 'install ok half-configured'|'install ok unpacked') ;; *) return 1;; esac; }
hold_lock() {
    systemctl stop r356e-registry-lock 2>/dev/null || true
    systemd-run --unit=r356e-registry-lock -- /bin/sh -ec \
        "exec 9<$lock; flock -x 9; touch $work/lock-held; exec sleep 200" >/dev/null
    for attempt in $(seq 1 50); do test -e "$work/lock-held" && break; sleep 0.2; done
    test -f "$work/lock-held"
    lock_rc=0; flock -nx "$lock" true || lock_rc=$?
    test "$lock_rc" = 1
}

# bash does not exit on a failing command whose status is inverted with "!", so "! cmp -s a b" proves nothing under
# set -e. Require the new D-Bus id explicitly.
require_new_bus() {
    if cmp -s "$1" "$2"; then echo "D-Bus id unchanged: no cold boot happened between $1 and $2" >&2; exit 3; fi
    printf 'D-Bus id changed across the cold boot: %s -> %s\n' "$(sed 's/.*data":\["//; s/"\]}//' "$1")" "$(sed 's/.*data":\["//; s/"\]}//' "$2")"
}
gate_conf=/run/systemd/generator.early/kura.service.d/90-kura-deployment-maintenance.conf
expect_unconfigured_runtime() {
    local when=${1:-in this boot} st
    if test "$name" != deployment; then
        systemctl is-active --quiet kura; wait_deferred
        echo "launcher deferring $name ($when, $(deferred) lines)"
        return 0
    fi
    # Deployment owns the Main gate: while it is not configured, the generator adds an assertion that rejects
    # the start job, so Main stays enabled and inactive instead of starting with deferred bundles.
    test -e "$gate_conf"; cat "$gate_conf"
    systemctl start kura 2>&1 | tail -1 || true
    # Query each property separately: systemctl prints properties in its own order, not the requested one.
    st="ActiveState=$(systemctl show -p ActiveState --value kura) SubState=$(systemctl show -p SubState --value kura) MainPID=$(systemctl show -p MainPID --value kura) ControlPID=$(systemctl show -p ControlPID --value kura) NRestarts=$(systemctl show -p NRestarts --value kura) AssertResult=$(systemctl show -p AssertResult --value kura) UnitFileState=$(systemctl show -p UnitFileState --value kura)"
    echo "kura.service with Deployment not configured ($when): $st"
    test "$st" = 'ActiveState=inactive SubState=dead MainPID=0 ControlPID=0 NRestarts=0 AssertResult=no UnitFileState=enabled'
    journalctl -b --no-pager --since "-2min" | grep -m1 "start assertion failed" | cut -c1-170 || true
    ls -la /opt/eclipse/kura-deployment-main-gate/ | awk 'NR>1{print $1, $5, $NF}'
}

case "$phase" in
install-purge-clean)
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$(dpkg-deb -f "$old" Version)"
    test -f "$new"; dpkg --compare-versions "$(dpkg-deb -f "$new" Version)" gt "$(dpkg-deb -f "$old" Version)" && echo 'retained successor is newer than the release package'
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    mkdir -p "$work/i" "$work/u"
    stop_main
    payload > "$work/seed.payload"
    cp "$registry" "$work/installed-registry"
    sed "/^$name\$/d" "$registry" > "$work/other-siblings"
    originals > "$work/seed.retained"
    rc=0; dpkg --purge "$pkg" > "$work/i/purge.dpkg" 2>&1 || rc=$?
    tail -3 "$work/i/purge.dpkg"
    printf 'clean-purge=%s\n' "$rc"; test "$rc" = 0
    test -z "$(dpkg --audit)"; ! dpkg-query -W "$pkg" 2>/dev/null; cmp "$registry" "$work/other-siblings"
    systemctl start kura; agent
    ;;
install-interrupt)
    ! dpkg-query -W "$pkg" 2>/dev/null
    stop_main; prove
    test ! -e "$work/i/attempted"
    hold_lock
    touch "$work/i/attempted"
    rc=0; dpkg -i "$old" > "$work/i/interrupt.dpkg" 2>&1 || rc=$?
    cat "$work/i/interrupt.dpkg"
    systemctl stop r356e-registry-lock
    printf 'dpkg-i-with-registry-lock-held=%s status=%s\n' "$rc" "$(dpkg-query -W -f="$format" "$pkg" 2>/dev/null || true)"
    test "$rc" = 1; unconfigured
    printf 'interruption=%s\n' "$(dpkg-query -W -f="$format" "$pkg")"
    payload > "$work/i/on-disk.payload"; cmp "$work/seed.payload" "$work/i/on-disk.payload" && echo 'payload on disk identical to the configured package'
    ! grep -Fxq "$name" "$registry"; printf 'registry entry absent; audit rows %s\n' "$(dpkg --audit | grep -c . || true)"
    prove
    ;;
install-verify)
    unconfigured; ! grep -Fxq "$name" "$registry"
    payload > "$work/i/on-disk2.payload"; cmp "$work/seed.payload" "$work/i/on-disk2.payload"
    echo 'payload on disk identical to the configured package; registry entry absent'
    dpkg --audit; state
    systemctl start kura >/dev/null 2>&1 || true; expect_unconfigured_runtime
    agent; dbus > "$work/dbus.before-i"
    ;;
install-cold-check)
    unconfigured
    printf 'Root now %s\n' "$(stat -c '%d:%i' /)"
    dbus > "$work/dbus.cold-i"; require_new_bus "$work/dbus.before-i" "$work/dbus.cold-i"
    payload > "$work/i/cold.payload"; cmp "$work/seed.payload" "$work/i/cold.payload" && echo 'payload unchanged across the cold boot'
    ! grep -Fxq "$name" "$registry"
    expect_unconfigured_runtime after the cold boot
    printf 'audit rows %s\n' "$(dpkg --audit | grep -c . || true)"; agent; state
    ;;
install-resume)
    unconfigured; stop_main
    test ! -e "$work/i/resume-attempted"; touch "$work/i/resume-attempted"
    rc=0; dpkg --configure "$pkg" > "$work/i/resume.dpkg" 2>&1 || rc=$?
    cat "$work/i/resume.dpkg"
    printf 'same-root-dpkg-configure=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    cmp <(sort "$registry") <(sort "$work/installed-registry") && echo 'registry entries as before the round'
    payload > "$work/i/configured.payload"; cmp "$work/seed.payload" "$work/i/configured.payload" && echo 'payload identical after configure'
    prove
    test ! -e "$gate_conf" && echo 'Main gate assertion is gone after configure' || echo 'NOTE: Main gate assertion still present after configure'
    systemctl start kura; agent
    ;;
u-purge-clean)
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    stop_main
    payload > "$work/u/seed.payload"; cmp "$work/seed.payload" "$work/u/seed.payload"
    cp "$registry" "$work/u/baseline.registry"
    originals > "$work/u/seed.retained"; cmp "$work/seed.retained" "$work/u/seed.retained"
    rc=0; dpkg --purge "$pkg" > "$work/u/purge.dpkg" 2>&1 || rc=$?
    printf 'clean-purge=%s\n' "$rc"; test "$rc" = 0
    test -z "$(dpkg --audit)"; ! dpkg-query -W "$pkg" 2>/dev/null; ! grep -Fxq "$name" "$registry"
    echo purged-clean
    ;;
u-unpack)
    ! dpkg-query -W "$pkg" 2>/dev/null
    rc=0; dpkg --unpack "$old" > "$work/u/unpack.dpkg" 2>&1 || rc=$?
    tail -6 "$work/u/unpack.dpkg"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok unpacked'
    payload > "$work/u/unpacked.payload"; cmp "$work/u/seed.payload" "$work/u/unpacked.payload" && echo 'payload on disk identical to the configured package'
    ! grep -Fxq "$name" "$registry"; printf 'registry entry absent; audit rows %s\n' "$(dpkg --audit | grep -c . || true)"
    prove
    systemctl start kura >/dev/null 2>&1 || true; expect_unconfigured_runtime
    agent; state; dbus > "$work/dbus.before-u"
    ;;
u-cold-check)
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok unpacked'
    printf 'Root now %s\n' "$(stat -c '%d:%i' /)"
    dbus > "$work/dbus.cold-u"; require_new_bus "$work/dbus.before-u" "$work/dbus.cold-u"
    payload > "$work/u/cold.payload"; cmp "$work/u/seed.payload" "$work/u/cold.payload" && echo 'payload unchanged across the cold boot'
    ! grep -Fxq "$name" "$registry"; expect_unconfigured_runtime after the cold boot; agent; state
    ;;
u-configure)
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok unpacked'
    stop_main
    rc=0; dpkg --configure "$pkg" > "$work/u/configure.dpkg" 2>&1 || rc=$?
    tail -6 "$work/u/configure.dpkg"; printf 'dpkg-configure=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    payload > "$work/u/configured.payload"; cmp "$work/u/seed.payload" "$work/u/configured.payload" && echo 'payload identical after configure'
    cmp <(sort "$registry") <(sort "$work/u/baseline.registry") && echo 'registry entries as before the round'
    test ! -e "$gate_conf" && echo 'Main gate assertion is gone after configure' || echo 'NOTE: Main gate assertion still present after configure'
    systemctl start kura; agent
    ;;
u-downgrade)
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    stop_main
    grep "  /srv/yofc-r356e/$role-r356.deb$" "$PWD/successors.sha256" | sha256sum --status -c -
    rc=0; dpkg -i "$new" > "$work/u/upgrade.dpkg" 2>&1 || rc=$?; test "$rc" = 0
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$(dpkg-deb -f "$new" Version)"
    rc=0; dpkg -i "$old" > "$work/u/downgrade.dpkg" 2>&1 || rc=$?
    tail -8 "$work/u/downgrade.dpkg"; printf 'downgrade-dpkg=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$(dpkg-deb -f "$old" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    cmp <(sort "$registry") <(sort "$work/u/baseline.registry")
    payload > "$work/u/downgraded.payload"; cmp "$work/u/seed.payload" "$work/u/downgraded.payload" && echo 'payload identical to the original package after downgrade'
    grep -i "downgrad" "$work/u/downgrade.dpkg" | head -2
    prove
    systemctl start kura; agent
    ;;
*) exit 2;;
esac
