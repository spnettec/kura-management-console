#!/bin/bash
# R356: upgrade the installed Artemis release package to its same-commit successor (revision 356), then check the
# state after the cold boot. Derived from R354's upgrade-guest.sh.
set -euo pipefail
umask 077
cd /srv/yofc-r356e
test "$(hostname)" = yofc-component-artemis-r356e-20261207
test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
pkg=kura-artemis; name=artemis; phase=$1
work=/srv/yofc-r356e/kura-artemis; mkdir -p "$work/upgrade"
registry=/opt/eclipse/kura/framework/sibling-install-order
old="/srv/yofc-r356e/artemis.deb"; new="/srv/yofc-r356e/artemis-r356.deb"
format='${Status} ${Version}'
agent() {
    local id; id=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
    python3 /usr/lib/kura-management-agent/runtime_setup.py status --request-id "$id" > "$work/upgrade/status-$phase.json"
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["currentReadiness"]=="READY" and d["state"]=="APPLIED", d; print("Agent", d["state"], d["currentReadiness"])' "$work/upgrade/status-$phase.json"
    systemctl is-active kura kura-management-agent-v2 | paste -sd' '
}
originals() { sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml /etc/kura/credentials/kura_encryption_key /var/lib/kura-management-agent-admin/*.json /var/lib/kura-management-agent-runtime/remote-management.json; }
payload_paths() { dpkg -L "$pkg" | while IFS= read -r f; do if test -L "$f"; then printf 'LINK %s -> %s\n' "$f" "$(readlink "$f")"; elif test -f "$f"; then echo "$f"; fi; done | sort; }
payload_hashes() { payload_paths | grep -v '^LINK' | while IFS= read -r f; do sha256sum "$f"; done; }
case "$phase" in
baseline)
    sha256sum --strict --check /srv/yofc-r356e/successors.sha256
    dpkg-deb -f "$old" Package Version | paste -sd' '; dpkg-deb -f "$new" Package Version | paste -sd' '
    test "$(dpkg-deb -f "$new" Package)" = "$pkg"
    dpkg --compare-versions "$(dpkg-deb -f "$new" Version)" gt "$(dpkg-deb -f "$old" Version)" && echo 'successor version is greater'
    test "$(dpkg-query -W -f="$format" "$pkg")" = "install ok installed $(dpkg-deb -f "$old" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
    payload_paths > "$work/upgrade/old.paths"; payload_hashes > "$work/upgrade/old.hashes"
    originals > "$work/upgrade/seed.retained"; cp "$registry" "$work/upgrade/old.registry"
    printf 'old payload: %s files, %s links\n' "$(grep -vc '^LINK' "$work/upgrade/old.paths")" "$(grep -c '^LINK' "$work/upgrade/old.paths")"
    ;;
upgrade)
    test -f "$work/upgrade/old.paths"; test ! -e "$work/upgrade/attempted"
    systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
    touch "$work/upgrade/attempted"
    rc=0; dpkg -i "$new" > "$work/upgrade/upgrade.dpkg" 2>&1 || rc=$?
    cat "$work/upgrade/upgrade.dpkg"; printf 'same-root-successor-dpkg-install=%s\n' "$rc"; test "$rc" = 0
    test "$(dpkg-query -W -f="$format" "$pkg")" = "install ok installed $(dpkg-deb -f "$new" Version)"
    test -z "$(dpkg --audit)"; test "$(grep -Fxc "$name" "$registry")" = 1
    cmp <(sort "$registry") <(sort "$work/upgrade/old.registry") && echo 'registry entries unchanged'
    payload_paths > "$work/upgrade/new.paths"; cmp "$work/upgrade/old.paths" "$work/upgrade/new.paths" && echo 'same payload paths and links'
    payload_hashes > "$work/upgrade/new.hashes"
    same=$(comm -12 <(sort "$work/upgrade/old.hashes") <(sort "$work/upgrade/new.hashes") | wc -l); total=$(wc -l < "$work/upgrade/new.hashes")
    printf 'byte-identical files %s of %s; differing:\n' "$same" "$total"
    comm -23 <(sort "$work/upgrade/old.hashes") <(sort "$work/upgrade/new.hashes") | awk '{print "  " $2}'
    originals > "$work/upgrade/upgraded.retained"; cmp "$work/upgrade/seed.retained" "$work/upgrade/upgraded.retained" && echo 'original records unchanged'
    systemctl start kura; sleep 3
    echo '--- is-not-configured lines in the last two minutes, verbatim:'
    journalctl -b --no-pager --since "-2min" -u kura.service -o short-precise | grep 'is not configured' | cut -c1-260 || true
    agent
    ;;
cold-final)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    dpkg-query -W -f="$pkg \${db:Status-Status} \${Version}\n" "$pkg"
    test -z "$(dpkg --audit)"
    printf 'Registry='; paste -sd, "$registry"
    cmp <(sort "$registry") <(sort "$work/upgrade/old.registry") && echo 'registry entries unchanged after the upgrade and the cold boot'
    originals > "$work/upgrade/cold.retained"; cmp "$work/upgrade/seed.retained" "$work/upgrade/cold.retained" && echo 'original records unchanged after the cold boot'
    payload_paths > "$work/upgrade/cold.paths"; payload_hashes > "$work/upgrade/cold.hashes"
    cmp "$work/upgrade/new.paths" "$work/upgrade/cold.paths" && cmp "$work/upgrade/new.hashes" "$work/upgrade/cold.hashes" && echo 'payload identical to the state right after the upgrade'
    printf 'Root now %s\n' "$(stat -c '%d:%i' /)"
    printf 'launcher deferring lines this boot: %s\n' "$(journalctl -b --no-pager -u kura.service | grep -c 'is not configured' || true)"
    echo '--- kura.service journal lines containing is-not-configured, this boot, verbatim:'
    journalctl -b --no-pager -u kura.service -o short-precise | grep 'is not configured' | cut -c1-260 || true
    echo "--- launcher deferring-its-bundles lines this boot: $(journalctl -b --no-pager -u kura.service | grep -c 'deferring its bundles' || true)"
    echo "--- kura starts this boot: $(journalctl -b --no-pager -u kura.service | grep -c 'Starting kura.service' || true); generator invocations: $(journalctl -b --no-pager -u kura.service | grep -c 'gen_config_ini' || true)"
    systemctl show -p ActiveState -p MainPID kura | paste -sd' '
    ;;
esac
