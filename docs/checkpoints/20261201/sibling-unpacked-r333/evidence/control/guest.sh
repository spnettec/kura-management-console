#!/bin/bash
# R333: one sibling package: unpacked state (files on disk, postinst not run) survives a same-Root cold boot while
# Core defers its bundles; dpkg --configure completes it; then an in-place downgrade back to the original deb.
set -euo pipefail
umask 077
cd /srv/yofc-r333
test "$(hostname)" = yofc-sibling-unpacked-r333-20261206
test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
pkg=$1; name=$2; phase=$3
app=/opt/eclipse/kura; registry=$app/framework/sibling-install-order
work=/srv/yofc-r333/$pkg; mkdir -p "$work/u"
format='${Status} ${Version}'
agent() {
    local id; id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > "$work/u/status-$phase.json"
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["currentReadiness"]=="READY" and d["state"]=="APPLIED", d; print("Agent", d["state"], d["currentReadiness"])' "$work/u/status-$phase.json"
    systemctl is-active kura | paste -sd' '
}
originals() { sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml /etc/kura/credentials/kura_encryption_key /var/lib/kura-management-agent-admin/*.json /var/lib/kura-management-agent-runtime/remote-management.json; }
payload() { dpkg -L "$pkg" | while IFS= read -r f; do if test -L "$f"; then printf 'LINK %s -> %s\n' "$f" "$(readlink "$f")"; elif test -f "$f"; then sha256sum "$f"; fi; done | sort; }
state() { dpkg-query -W -f="$pkg \${Status} \${Version}\n" "$pkg" 2>&1 || :; printf 'Registry='; paste -sd, "$registry"; printf 'Audit-rows=%s\n' "$(dpkg --audit | grep -c . || true)"; }
deferred() { journalctl -u kura.service --no-pager --since "-4min" -o cat | grep -c "Debian sibling '$name' is not configured; deferring its bundles" || true; }
case "$phase" in
baseline)
    test "$(dpkg-query -W -f="$format" "$pkg")" = "install ok installed $(dpkg-deb -f "$name.deb" Version)"
    test -f "$name-r325.deb"; dpkg --compare-versions "$(dpkg-deb -f "$name-r325.deb" Version)" gt "$(dpkg-deb -f "$name.deb" Version)" && echo 'successor is newer'
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    systemctl stop kura; payload > "$work/u/seed.payload"; cp "$registry" "$work/u/baseline.registry"
    originals > "$work/u/seed.retained"; sha256sum "$name.deb" "$name-r325.deb" > "$work/u/debs.sha256"
    echo "seed payload $(wc -l < "$work/u/seed.payload") entries"; state
    ;;
purge-clean)
    rc=0; dpkg --purge "$pkg" > "$work/u/purge.dpkg" 2>&1 || rc=$?; test "$rc" = 0; test -z "$(dpkg --audit)"; ! dpkg-query -W "$pkg" 2>/dev/null; ! grep -Fxq "$name" "$registry"; echo purged-clean
    ;;
unpack)
    ! dpkg-query -W "$pkg" 2>/dev/null
    rc=0; dpkg --unpack "$name.deb" > "$work/u/unpack.dpkg" 2>&1 || rc=$?; cat "$work/u/unpack.dpkg"; test "$rc" = 0
    test "$(dpkg-query -W -f='${Status}' "$pkg")" = 'install ok unpacked'
    payload > "$work/u/unpacked.payload"; cmp "$work/u/seed.payload" "$work/u/unpacked.payload" && echo 'payload on disk identical to the configured package'
    ! grep -Fxq "$name" "$registry"; printf 'registry entry absent; audit rows %s\n' "$(dpkg --audit | grep -c . || true)"
    originals > "$work/u/unpack.retained"; cmp "$work/u/seed.retained" "$work/u/unpack.retained" && echo 'original records unchanged'
    systemctl start kura; sleep 4; test "$(deferred)" -ge 1; echo "launcher deferred $name ($(deferred) lines)"; agent; state
    ;;
cold-check)
    printf 'Root now %s (before %s)\n' "$(stat -c '%d:%i' /)" "$(cat root)"
    test "$(dpkg-query -W -f='${Status}' "$pkg")" = 'install ok unpacked'
    payload > "$work/u/cold.payload"; cmp "$work/u/seed.payload" "$work/u/cold.payload" && echo 'payload unchanged across the cold boot'
    ! grep -Fxq "$name" "$registry"; systemctl is-active --quiet kura; test "$(deferred)" -ge 1; echo "launcher still deferring $name after the cold boot"; agent; state
    ;;
configure)
    test "$(dpkg-query -W -f='${Status}' "$pkg")" = 'install ok unpacked'
    systemctl stop kura
    rc=0; dpkg --configure "$pkg" > "$work/u/configure.dpkg" 2>&1 || rc=$?; cat "$work/u/configure.dpkg"; printf 'dpkg-configure=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "install ok installed $(dpkg-deb -f "$name.deb" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    payload > "$work/u/configured.payload"; cmp "$work/u/seed.payload" "$work/u/configured.payload" && echo 'payload identical after configure'
    cmp <(sort "$registry") <(sort "$work/u/baseline.registry"); systemctl start kura; agent; state
    ;;
downgrade)
    test "$(dpkg-query -W -f='${Status}' "$pkg")" = 'install ok installed'
    systemctl stop kura
    rc=0; dpkg -i "$name-r325.deb" > "$work/u/upgrade.dpkg" 2>&1 || rc=$?; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "install ok installed $(dpkg-deb -f "$name-r325.deb" Version)"
    rc=0; dpkg -i "$name.deb" > "$work/u/downgrade.dpkg" 2>&1 || rc=$?; cat "$work/u/downgrade.dpkg"; printf 'downgrade-dpkg=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "install ok installed $(dpkg-deb -f "$name.deb" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    cmp <(sort "$registry") <(sort "$work/u/baseline.registry")
    payload > "$work/u/downgraded.payload"; cmp "$work/u/seed.payload" "$work/u/downgraded.payload" && echo 'payload identical to the original package after downgrade'
    grep -i "downgrad" "$work/u/downgrade.dpkg" | head -2; systemctl start kura; agent; state
    ;;
esac
