#!/bin/bash
# R323: one sibling package at a time. Interrupt a direct purge of the installed
# package (its files are gone, postrm has not completed), cold-boot the same
# Root, resume the purge, reinstall the retained package.
set -euo pipefail
umask 077
cd /srv/yofc-r323
test "$(hostname)" = yofc-sibling-purge-interrupt-r323-20261206
test "$(stat -c '%i' /)" = "$(cut -d: -f2 "$PWD/root")"   # same Root inode; the device number is host mount numbering
sha256sum --status -c machine.sha256

pkg=$1; name=$2; phase=$3
app=/opt/eclipse/kura
registry=$app/framework/sibling-install-order
lock=$registry.lock
dir=$app/siblings/$name
work="$PWD/$pkg"
format='${Status}'
admin=/var/lib/kura-management-agent-admin

dbus() { busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId; }
agent() {
    systemctl is-active kura-management-agent-v2 NetworkManager kura-key-recovery
    local pid
    pid=$(systemctl show -p MainPID --value kura-management-agent-v2)
    test "$pid" -gt 1
    test "$(awk '/^Uid:/{print $2}' "/proc/$pid/status")" -gt 0
    grep -Eq '^CapEff:[[:space:]]+0000000000000000$' "/proc/$pid/status"
    grep -Eq '^NoNewPrivs:[[:space:]]+1$' "/proc/$pid/status"
    awk '/^(Uid|CapEff|NoNewPrivs):/{print}' "/proc/$pid/status"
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
        "$admin/initialization.json" "$admin/kura-peer-current.json" "$admin/material-current.json" \
        "$admin/kura-remote-switch-current.json" /var/lib/kura-management-agent-runtime/remote-management.json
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
prove_originals() { originals > "$work/$phase.retained"; cmp "$work/seed.retained" "$work/$phase.retained"; printf '%s original records unchanged\n' "$(wc -l < "$work/$phase.retained")"; }

case "$phase" in
baseline)
    test -f "$name.deb"
    mkdir -p "$work"
    sha256sum "$name.deb" > "$work/deb.sha256"
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$(dpkg-deb -f "$name.deb" Version)"
    test "$(dpkg-deb -f "$name.deb" Package)" = "$pkg"
    test "$(grep -Fxc "$name" "$registry")" = 1
    test -z "$(dpkg --audit)"
    test ! -e "$work/seed.retained"
    stop_main
    dbus > "$work/dbus.original"
    cp "$registry" "$work/installed-registry"
    sed "/^$name\$/d" "$registry" > "$work/other-siblings"
    payload > "$work/seed.payload"
    printf 'payload files %s\n' "$(wc -l < "$work/seed.payload")"
    originals > "$work/seed.retained"
    cat "$work/seed.retained" | cut -c1-110
    printf 'Registry='; paste -sd, "$registry"
    agent
    ;;
interrupt)
    test -f "$work/seed.retained"
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test ! -e "$work/purge-attempted"
    stop_main
    prove_originals
    systemctl stop r323-registry-lock 2>/dev/null || true
    unlink "$work/lock-held" 2>/dev/null || true
    test ! -e "$work/lock-held"
    systemd-run --unit=r323-registry-lock -- /bin/sh -ec \
        "exec 9<$lock; flock -x 9; touch $work/lock-held; exec sleep 150" >/dev/null
    for attempt in $(seq 1 50); do test -e "$work/lock-held" && break; sleep 0.2; done
    test -f "$work/lock-held"
    lock_rc=0; flock -nx "$lock" true || lock_rc=$?
    test "$lock_rc" = 1
    touch "$work/purge-attempted"
    rc=0
    dpkg --purge "$pkg" > "$work/interrupt.dpkg" 2>&1 || rc=$?
    cat "$work/interrupt.dpkg"
    systemctl stop r323-registry-lock
    printf 'installed-direct-purge-held-lock=%s status=%s\n' "$rc" "$(dpkg-query -W -f="$format" "$pkg" 2>/dev/null || true)"
    if test "$rc" = 1 && test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'; then
        echo 'interruption=postrm-registry-lock-timeout'
    else
        # The maintainer scripts do not wait for the registry lock: restore the
        # package and interrupt dpkg itself once its files are gone.
        test "$rc" = 0
        test ! -e "$work/purge-attempted-killed"
        dpkg -i "$name.deb" > "$work/restore.dpkg" 2>&1
        test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
        cmp "$registry" "$work/installed-registry"
        payload > "$work/seed.payload"
        touch "$work/purge-attempted-killed"
        systemd-run --unit=r323-dpkg-purge -- dpkg --purge "$pkg" >/dev/null
        seen=0
        for attempt in $(seq 1 400); do
            if test "$(dpkg-query -W -f="$format" "$pkg" 2>/dev/null || true)" = 'purge ok half-installed'; then seen=1; break; fi
            sleep 0.05
        done
        test "$seen" = 1
        pid=$(systemctl show -p MainPID --value r323-dpkg-purge)
        test "$pid" -gt 1
        systemctl kill --kill-whom=all -s SIGKILL r323-dpkg-purge 2>/dev/null || true
        sleep 1
        systemctl reset-failed r323-dpkg-purge 2>/dev/null || true
        echo 'interruption=dpkg-killed-after-file-removal'
    fi
    ;;
verify-interrupted)
    test -f "$work/purge-attempted"
    printf 'status=%s\n' "$(dpkg-query -W -f="$format" "$pkg")"
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'
    test -z "$(find "$dir" -type f 2>/dev/null)"
    cmp "$registry" "$work/installed-registry"
    prove_originals
    state
    agent
    ;;
cold-check)
    printf 'Root now %s (before the cold boot %s); container / machine identity\n' "$(stat -c '%d:%i' /)" "$(cat "$PWD/root")"
    test -f "$work/purge-attempted"
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'
    dbus > "$work/dbus.cold"
    ! cmp -s "$work/dbus.original" "$work/dbus.cold"
    cmp "$registry" "$work/installed-registry"
    prove_originals
    state
    agent
    ;;
resume)
    test -f "$work/purge-attempted"
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'purge ok half-installed'
    test ! -e "$work/purge-resume-attempted"
    stop_main
    prove_originals
    touch "$work/purge-resume-attempted"
    rc=0
    dpkg --purge "$pkg" > "$work/resume.dpkg" 2>&1 || rc=$?
    cat "$work/resume.dpkg"
    printf 'same-root-dpkg-purge-resume=%s\n' "$rc"
    test "$rc" = 0
    test -z "$(dpkg --audit)"
    ! dpkg-query -W "$pkg" 2>/dev/null
    test ! -e "$dir"
    cmp "$registry" "$work/other-siblings"
    prove_originals
    state
    systemctl start kura
    agent
    ;;
reinstall)
    test -f "$work/purge-resume-attempted"
    sha256sum --status -c "$work/deb.sha256"
    stop_main
    prove_originals
    if test ! -e "$work/reinstall-attempted"; then
        touch "$work/reinstall-attempted"
        rc=0
        dpkg -i "$name.deb" > "$work/reinstall.dpkg" 2>&1 || rc=$?
        cat "$work/reinstall.dpkg"
        printf 'same-root-original-dpkg-install=%s\n' "$rc"
        test "$rc" = 0
    else
        echo 'reinstall already applied; verifying'
    fi
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test -z "$(dpkg --audit)"
    # A reinstall appends the sibling again: the same entries, not necessarily the former order.
    cmp <(sort "$registry") <(sort "$work/installed-registry")
    cmp <(sed "/^$name\$/d" "$registry") "$work/other-siblings"
    printf 'Registry='; paste -sd, "$registry"
    payload > "$work/reinstalled.payload"
    cmp "$work/seed.payload" "$work/reinstalled.payload"
    printf 'payload identical after reinstall (%s entries)\n' "$(wc -l < "$work/reinstalled.payload")"
    prove_originals
    state
    systemctl start kura
    agent
    ;;
purge-clean)
    # Start of the install-interruption cycle: remove the installed package cleanly.
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test ! -e "$work/install-cycle"
    stop_main
    mkdir "$work/install-cycle"
    payload > "$work/install-cycle/seed.payload"
    cmp "$work/seed.payload" "$work/install-cycle/seed.payload"
    cp "$registry" "$work/install-cycle/installed-registry"
    sed "/^$name\$/d" "$registry" > "$work/install-cycle/other-siblings"
    rc=0; dpkg --purge "$pkg" > "$work/install-cycle/purge.dpkg" 2>&1 || rc=$?
    test "$rc" = 0
    test -z "$(dpkg --audit)"
    ! dpkg-query -W "$pkg" 2>/dev/null
    systemctl start kura
    agent
    ;;
install-interrupt)
    ! dpkg-query -W "$pkg" 2>/dev/null
    stop_main
    originals > "$work/install-cycle/seed.retained"
    systemctl stop r323-registry-lock 2>/dev/null || true
    unlink "$work/lock-held" 2>/dev/null || true
    systemd-run --unit=r323-registry-lock -- /bin/sh -ec \
        "exec 9<$lock; flock -x 9; touch $work/lock-held; exec sleep 150" >/dev/null
    for attempt in $(seq 1 50); do test -e "$work/lock-held" && break; sleep 0.2; done
    test -f "$work/lock-held"
    rc=0
    dpkg -i "$name.deb" > "$work/install-cycle/interrupt.dpkg" 2>&1 || rc=$?
    cat "$work/install-cycle/interrupt.dpkg"
    systemctl stop r323-registry-lock
    printf 'installed-direct-install-held-lock=%s status=%s\n' "$rc" "$(dpkg-query -W -f="$format" "$pkg" 2>/dev/null || true)"
    test "$rc" = 1
    status=$(dpkg-query -W -f="$format" "$pkg")
    case "$status" in 'install ok half-configured'|'install ok unpacked') ;; *) exit 4;; esac
    printf 'interruption=%s\n' "$status"
    payload > "$work/install-cycle/unpacked.payload"
    cmp "$work/install-cycle/seed.payload" "$work/install-cycle/unpacked.payload"
    ;;
verify-install)
    test -f "$work/install-cycle/interrupt.dpkg"
    case "$(dpkg-query -W -f="$format" "$pkg")" in 'install ok half-configured'|'install ok unpacked') ;; *) exit 4;; esac
    ! grep -Fxq "$name" "$registry"
    payload > "$work/install-cycle/unpacked.payload"
    cmp "$work/install-cycle/seed.payload" "$work/install-cycle/unpacked.payload"
    echo 'payload on disk identical to the configured package; registry entry absent'
    dpkg --audit
    state
    systemctl start kura
    agent
    ;;
install-cold-check)
    test -f "$work/install-cycle/interrupt.dpkg"
    printf 'Root now %s (before the cold boot %s)\n' "$(stat -c '%d:%i' /)" "$(cat "$PWD/root")"
    test "$(dpkg-query -W -f="$format" "$pkg")" = "$(cat "$work/install-cycle/status.cold" 2>/dev/null || dpkg-query -W -f="$format" "$pkg")"
    case "$(dpkg-query -W -f="$format" "$pkg")" in 'install ok half-configured'|'install ok unpacked') ;; *) exit 4;; esac
    dpkg-query -W -f="$format" "$pkg" > "$work/install-cycle/status.cold"
    dbus > "$work/dbus.cold2"
    payload > "$work/install-cycle/cold.payload"
    cmp "$work/install-cycle/seed.payload" "$work/install-cycle/cold.payload"
    ! grep -Fxq "$name" "$registry"
    systemctl is-active --quiet kura
    echo 'Kura active with the sibling not configured and not registered'
    gate=$(journalctl -b --no-pager -u kura.service | grep -c "Debian sibling '$name' is not configured; deferring its bundles" || true)
    test "$gate" -ge 1
    journalctl -b --no-pager -u kura.service | grep "Debian sibling '$name' is not configured; deferring its bundles" | tail -2 | cut -c1-160
    dpkg --audit
    agent
    ;;
install-resume)
    stop_main
    test ! -e "$work/install-cycle/resume-attempted"
    touch "$work/install-cycle/resume-attempted"
    rc=0; dpkg --configure "$pkg" > "$work/install-cycle/resume.dpkg" 2>&1 || rc=$?
    cat "$work/install-cycle/resume.dpkg"
    printf 'same-root-dpkg-configure=%s\n' "$rc"
    test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = 'install ok installed'
    test -z "$(dpkg --audit)"
    test "$(grep -Fxc "$name" "$registry")" = 1
    payload > "$work/install-cycle/configured.payload"
    cmp "$work/install-cycle/seed.payload" "$work/install-cycle/configured.payload"
    echo 'payload identical after configure'
    printf 'Registry='; paste -sd, "$registry"
    systemctl start kura
    agent
    ;;
*) exit 2;;
esac
