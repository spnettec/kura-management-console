#!/bin/bash
# R364 guest. For one component package: the in-place upgrade to its same-commit successor is interrupted in the
# postinst (the registry lock is held, the addon install script gives up waiting), the container is cold-booted in
# the half-configured state, dpkg --configure finishes the upgrade, then the release package is installed back.
set -euo pipefail
umask 077
cd /srv/yofc-r364
test "$(hostname)" = yofc-sibling-upgrade-interrupt-r364-20261207
test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
pkg=$1; name=$2; phase=$3; role=${4:-$name}
registry=/opt/eclipse/kura/framework/sibling-install-order
lock=$registry.lock
work="$PWD/$pkg"; mkdir -p "$work"
old="$PWD/$role.deb"; new="$PWD/$role-successor.deb"
format='${db:Status-Status} ${Version}'
gate=/run/systemd/generator.early/kura.service.d/90-kura-deployment-maintenance.conf
rows="kura-triton triton triton
kura-yofc-runtime yofc-runtime yofc-runtime
kura-camel camel camel
kura-opcua opcua opcua
kura-cloud cloud cloud
kura-container container container"

dbus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
agent() {
    systemctl is-active kura-management-agent-v2 NetworkManager kura-key-recovery | paste -sd' '
    local id
    id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > "$work/status-$phase.json"
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["currentReadiness"]=="READY" and d["state"]=="APPLIED", d; print("Agent", d["state"], d["currentReadiness"])' "$work/status-$phase.json"
}
originals() { sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml /etc/kura/credentials/kura_encryption_key /var/lib/kura-management-agent-admin/*.json /var/lib/kura-management-agent-runtime/remote-management.json; }
payload() { dpkg -L "$pkg" | while IFS= read -r f; do if test -L "$f"; then printf 'LINK %s -> %s\n' "$f" "$(readlink "$f")"; elif test -f "$f"; then sha256sum "$f"; fi; done | sort; }
prove() { originals > "$work/$phase.retained"; if cmp -s "$work/baseline.retained" "$work/$phase.retained"; then echo "$phase: original records unchanged"; else echo "$phase: ORIGINAL RECORDS CHANGED" >&2; return 1; fi; }
stop_main() { systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0; test "$(systemctl show -p ActiveState --value kura)" = inactive; }
deferral() { # lines naming this package in the CURRENT Main invocation (journalctl -b spans every boot of the container)
    local inv lines
    inv=$(systemctl show -p InvocationID --value kura); test -n "$inv"
    lines=$(journalctl _SYSTEMD_INVOCATION_ID="$inv" _SYSTEMD_UNIT=kura.service --no-pager -o short-precise | grep "deferring its bundles" || true)
    printf '%s\n' "$lines" | grep -c "Debian sibling '$name' is not configured; deferring its bundles" || true
}
wait_deferral() { local n; for attempt in $(seq 1 90); do n=$(deferral); if test "$n" -ge 1; then return 0; fi; sleep 1; done; return 1; }
hold_lock() {
    systemctl stop r364-registry-lock 2>/dev/null || true
    systemctl reset-failed r364-registry-lock 2>/dev/null || true
    systemd-run --unit=r364-registry-lock -- /bin/sh -ec \
        "exec 9<$lock; flock -x 9; touch $work/lock-held; exec sleep 200" >/dev/null
    for attempt in $(seq 1 50); do test -e "$work/lock-held" && break; sleep 0.2; done
    test -f "$work/lock-held"
    local lock_rc=0; flock -nx "$lock" true || lock_rc=$?
    test "$lock_rc" = 1
    echo "registry lock held by r364-registry-lock (another flock -nx is refused)"
}
registry_report() { printf 'registry: %s ; entries for %s: %s\n' "$(paste -sd, "$registry")" "$name" "$(grep -Fxc "$name" "$registry" || true)"; }

case "$phase" in
baseline)
    test "$(dpkg-query -W -f="$format" "$pkg")" = "installed $(dpkg-deb -f "$old" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    sha256sum --status "$new" && grep " $new$" "$PWD/successors.sha256" | sha256sum --status -c -
    dpkg --compare-versions "$(dpkg-deb -f "$new" Version)" gt "$(dpkg-deb -f "$old" Version)" && echo 'successor version is greater than the release version'
    stop_main
    payload > "$work/baseline.payload"
    originals > "$work/baseline.retained"; cp "$registry" "$work/baseline.registry"
    echo "release payload: $(grep -vc '^LINK' "$work/baseline.payload") files, $(grep -c '^LINK' "$work/baseline.payload") links"
    registry_report; agent; dbus > "$work/dbus.baseline"
    systemctl start kura; sleep 3
    ;;
interrupt)
    test -f "$work/baseline.payload"; test ! -e "$work/attempted"; touch "$work/attempted"
    stop_main
    hold_lock
    rc=0; dpkg -i "$new" > "$work/interrupt.dpkg" 2>&1 || rc=$?
    systemctl stop r364-registry-lock 2>/dev/null || true
    echo "--- dpkg output:"
    cut -c1-200 "$work/interrupt.dpkg" | tail -16
    printf 'interrupted-dpkg-install=%s (non-zero expected: a maintainer script gave up waiting for the registry lock)\n' "$rc"; test "$rc" != 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "half-configured $(dpkg-deb -f "$new" Version)"
    payload > "$work/half-configured.payload"
    echo "payload on disk at the successor: $(grep -vc '^LINK' "$work/half-configured.payload") files, $(grep -c '^LINK' "$work/half-configured.payload") links"
    registry_report
    printf 'audit rows: %s\n' "$(dpkg --audit | grep -c . || true)"; dpkg --audit | cut -c1-200
    prove; test "$(systemctl show -p MainPID --value kura)" = 0; agent
    ;;
cold-check)
    test "$(dpkg-query -W -f="$format" "$pkg")" = "half-configured $(dpkg-deb -f "$new" Version)"
    dbus > "$work/dbus.cold"
    if cmp -s "$work/dbus.baseline" "$work/dbus.cold"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the cold boot"
    payload > "$work/cold.payload"; if cmp -s "$work/half-configured.payload" "$work/cold.payload"; then echo 'payload unchanged across the cold boot'; else echo 'PAYLOAD CHANGED ACROSS THE COLD BOOT' >&2; exit 4; fi
    registry_report; printf 'audit rows: %s\n' "$(dpkg --audit | grep -c . || true)"
    prove
    if test "$name" != deployment; then
        systemctl is-active --quiet kura; wait_deferral
        echo "launcher lines naming $name in this Main invocation: $(deferral); gate assertion present: $(test -e "$gate" && echo yes || echo no)"
    else
        test -e "$gate"; echo "gate assertion while Deployment is not configured:"; cat "$gate"
        echo "kura.service: $(systemctl show -p UnitFileState -p ActiveState -p MainPID -p ControlPID -p NRestarts kura | paste -sd' ')"
        test "$(systemctl show -p MainPID --value kura)" = 0
    fi
    agent
    ;;
configure)
    test "$(dpkg-query -W -f="$format" "$pkg")" = "half-configured $(dpkg-deb -f "$new" Version)"
    stop_main; test ! -e "$work/resume-attempted"; touch "$work/resume-attempted"
    rc=0; dpkg --configure "$pkg" > "$work/configure.dpkg" 2>&1 || rc=$?
    cut -c1-200 "$work/configure.dpkg" | tail -8; printf 'dpkg-configure=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "installed $(dpkg-deb -f "$new" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    if cmp -s <(sort "$registry") <(sort "$work/baseline.registry"); then echo 'registry entries as before the round'; else echo 'REGISTRY ENTRIES CHANGED' >&2; exit 5; fi
    payload > "$work/configured.payload"; if cmp -s "$work/half-configured.payload" "$work/configured.payload"; then echo 'payload identical after the configure'; else echo 'PAYLOAD CHANGED BY THE CONFIGURE' >&2; exit 6; fi
    prove; test ! -e "$gate"
    systemctl start kura; sleep 3
    ;;
settled)
    systemctl is-active --quiet kura
    sleep 20
    n=$(deferral); echo "launcher lines naming $name in this Main invocation after 20 s: $n; all deferring lines: $(journalctl _SYSTEMD_INVOCATION_ID="$(systemctl show -p InvocationID --value kura)" _SYSTEMD_UNIT=kura.service --no-pager | grep -c 'deferring its bundles' || true)"
    test "$n" = 0
    ;;
downgrade)
    test "$(dpkg-query -W -f="$format" "$pkg")" = "installed $(dpkg-deb -f "$new" Version)"
    stop_main
    rc=0; dpkg -i "$old" > "$work/downgrade.dpkg" 2>&1 || rc=$?
    cut -c1-200 "$work/downgrade.dpkg" | tail -8; printf 'downgrade-dpkg=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "installed $(dpkg-deb -f "$old" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    if cmp -s <(sort "$registry") <(sort "$work/baseline.registry"); then echo 'registry entries as before the round'; else echo 'REGISTRY ENTRIES CHANGED' >&2; exit 5; fi
    payload > "$work/downgraded.payload"; if cmp -s "$work/baseline.payload" "$work/downgraded.payload"; then echo 'payload identical to the release package before the round'; else echo 'PAYLOAD DIFFERS FROM THE RELEASE PACKAGE' >&2; exit 7; fi
    prove; grep -i "downgrad" "$work/downgrade.dpkg" | head -2 || true
    systemctl start kura; sleep 3
    ;;
pre-final)
    dbus > "$work/dbus.pre-final"
    ;;
final)
    while read -r p n r; do
        test "$(dpkg-query -W -f="$format" "$p")" = "installed $(dpkg-deb -f "$PWD/$r.deb" Version)"
        test "$(grep -Fxc "$n" "$registry")" = 1
        echo "$p back at the release version; one registry entry for $n"
    done <<< "$rows"
    test -z "$(dpkg --audit)"
    dbus > "$work/dbus.final"
    if cmp -s "$work/dbus.pre-final" "$work/dbus.final"; then echo "D-Bus id unchanged: no cold boot" >&2; exit 3; fi
    echo "D-Bus id changed across the final cold boot"
    if cmp -s <(sort "$registry") <(sort "$PWD/kura-triton/baseline.registry"); then echo 'registry entries as at the start of the round'; else echo 'REGISTRY ENTRIES CHANGED' >&2; exit 5; fi
    registry_report; printf 'Registry=%s\n' "$(paste -sd, "$registry")"
    systemctl is-active --quiet kura; sleep 20
    echo "deferring lines in this Main invocation: $(journalctl _SYSTEMD_INVOCATION_ID="$(systemctl show -p InvocationID --value kura)" _SYSTEMD_UNIT=kura.service --no-pager | grep -c 'deferring its bundles' || true)"
    test "$(journalctl _SYSTEMD_INVOCATION_ID="$(systemctl show -p InvocationID --value kura)" _SYSTEMD_UNIT=kura.service --no-pager | grep -c 'deferring its bundles' || true)" = 0
    test ! -e "$gate"; agent
    ;;
*) exit 2;;
esac
