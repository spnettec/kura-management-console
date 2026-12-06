#!/bin/bash
# R357 guest. For one package: purge, unpack only, then (after the cold boot) read the launcher lines of the CURRENT
# Main invocation only, then configure. journalctl -b spans every container restart of this scene, so the journal is
# selected by the invocation id instead.
set -euo pipefail
umask 077
cd /srv/yofc-r357
test "$(hostname)" = yofc-launcher-boot-scope-r357-20261207
test "$(stat -c '%i' /)" = "$(cut -d: -f2 "$PWD/root")"
pkg=$1; name=$2; role=$3; phase=$4
registry=/opt/eclipse/kura/framework/sibling-install-order
work=/srv/yofc-r357/scope/$name; mkdir -p "$work"
gate=/run/systemd/generator.early/kura.service.d/90-kura-deployment-maintenance.conf
bus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
agent() {
    local id; id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > "$work/status-$phase.json"
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["currentReadiness"]=="READY" and d["state"]=="APPLIED", d; print("Agent", d["state"], d["currentReadiness"])' "$work/status-$phase.json"
}
case "$phase" in
unpack)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
    rc=0; dpkg --purge "$pkg" > "$work/purge.dpkg" 2>&1 || rc=$?; printf 'clean-purge=%s\n' "$rc"; test "$rc" = 0
    test -z "$(dpkg --audit)"; ! dpkg-query -W "$pkg" 2>/dev/null
    rc=0; dpkg --unpack "/srv/yofc-r357/$role.deb" > "$work/unpack.dpkg" 2>&1 || rc=$?; printf 'dpkg-unpack=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = unpacked
    ! grep -Fxq "$name" "$registry"
    bus > "$work/dbus.before"
    echo "unpacked in this boot; registry entry absent"
    ;;
cold-evidence)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = unpacked
    ! grep -Fxq "$name" "$registry"
    bus > "$work/dbus.after"
    if cmp -s "$work/dbus.before" "$work/dbus.after"; then echo "D-Bus id unchanged: no cold boot happened" >&2; exit 3; fi
    echo "D-Bus id changed across the cold boot"
    if test "$name" != deployment; then
        systemctl is-active --quiet kura
        inv=$(systemctl show -p InvocationID --value kura); test "${#inv}" = 32
        pid=$(systemctl show -p MainPID --value kura); test "$pid" -gt 1
        echo "current Main invocation $inv, MainPID $pid, started $(systemctl show -p ExecMainStartTimestamp --value kura)"
        lines=$(journalctl _SYSTEMD_INVOCATION_ID="$inv" _SYSTEMD_UNIT=kura.service --no-pager -o short-precise | grep "deferring its bundles" || true)
        printf '%s\n' "$lines" | cut -c1-200
        n=$(printf '%s\n' "$lines" | grep -c "Debian sibling '$name' is not configured; deferring its bundles" || true)
        echo "launcher lines naming $name in this invocation: $n; all deferring lines in this invocation: $(printf '%s\n' "$lines" | grep -c . || true)"
        test "$n" -ge 1
    else
        test -e "$gate"; cat "$gate"
        systemctl start kura 2>&1 | tail -1 || true
        st="ActiveState=$(systemctl show -p ActiveState --value kura) SubState=$(systemctl show -p SubState --value kura) MainPID=$(systemctl show -p MainPID --value kura) ControlPID=$(systemctl show -p ControlPID --value kura) NRestarts=$(systemctl show -p NRestarts --value kura) AssertResult=$(systemctl show -p AssertResult --value kura) UnitFileState=$(systemctl show -p UnitFileState --value kura)"
        echo "kura.service with Deployment unpacked after the cold boot: $st"
        test "$st" = 'ActiveState=inactive SubState=dead MainPID=0 ControlPID=0 NRestarts=0 AssertResult=no UnitFileState=enabled'
    fi
    agent
    ;;
configure)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = unpacked
    systemctl stop kura 2>/dev/null || true; test "$(systemctl show -p MainPID --value kura)" = 0
    rc=0; dpkg --configure "$pkg" > "$work/configure.dpkg" 2>&1 || rc=$?; printf 'dpkg-configure=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    systemctl start kura; agent
    ;;
esac
