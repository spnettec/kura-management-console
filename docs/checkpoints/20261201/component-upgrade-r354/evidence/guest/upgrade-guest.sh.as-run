#!/bin/bash
# R354: upgrade one installed component package to its successor (same commit, newer qualifier, revision 354).
set -euo pipefail
umask 077
cd /srv/yofc-r353
test "$(hostname)" = yofc-component-purge-interrupt-r353-20261207
test "$(stat -c '%i' /)" = "$(cut -d: -f2 root)"
pkg=$1; name=$2; phase=$3; role=${4:-$name}
work=/srv/yofc-r353/$pkg; mkdir -p "$work/upgrade"
registry=/opt/eclipse/kura/framework/sibling-install-order
old="/srv/yofc-r353/$role.deb"; new="/srv/yofc-r353/$role-r354.deb"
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
    test -f "$new"; sha256sum --status -c <(printf '%s  %s\n' "$(cat /srv/yofc-r353/$role-r354.sha256)" "$new") && echo 'staged successor digest matches the host build record'
    dpkg-deb -f "$old" Package Version | paste -sd' '; dpkg-deb -f "$new" Package Version | paste -sd' '
    test "$(dpkg-deb -f "$new" Package)" = "$pkg"
    dpkg --compare-versions "$(dpkg-deb -f "$new" Version)" gt "$(dpkg-deb -f "$old" Version)" && echo 'successor version is greater'
    dpkg --compare-versions "$(dpkg-query -W -f='${Version}' "$pkg")" eq "$(dpkg-deb -f "$old" Version)"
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
    comm -23 <(sort "$work/upgrade/old.hashes") <(sort "$work/upgrade/new.hashes") | awk '{print "  " $2}' | head -40
    originals > "$work/upgrade/upgraded.retained"; cmp "$work/upgrade/seed.retained" "$work/upgrade/upgraded.retained" && echo 'original records unchanged'
    systemctl start kura; sleep 3
    journalctl -b --no-pager --since "-2min" -u kura.service | grep -c "Debian sibling '$name' is not configured" || true
    agent
    ;;
cold-final)
    for p in kura-management-ui kura-deployment kura-wires kura-position; do
        test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
        dpkg-query -W -f="$p \${db:Status-Status} \${Version}\n" "$p"
    done
    test -z "$(dpkg --audit)"
    printf 'Registry='; paste -sd, "$registry"
    cmp <(sort "$registry") <(sort /srv/yofc-r353/kura-management-ui/upgrade/old.registry) && echo 'registry entries unchanged after all four upgrades and the cold boot'
    originals > /srv/yofc-r353/cold-final.retained
    for p in kura-management-ui kura-deployment kura-wires kura-position; do
        cmp /srv/yofc-r353/cold-final.retained "$p/upgrade/seed.retained" && printf '%s original records unchanged\n' "$p"
    done
    for p in kura-management-ui kura-deployment kura-wires kura-position; do
        pkg=$p
        payload_paths > "$p/upgrade/cold.paths"; payload_hashes > "$p/upgrade/cold.hashes"
        cmp "$p/upgrade/new.paths" "$p/upgrade/cold.paths" && cmp "$p/upgrade/new.hashes" "$p/upgrade/cold.hashes" && printf '%s payload identical to the state right after the upgrade\n' "$p"
    done
    printf 'Root now %s\n' "$(stat -c '%d:%i' /)"
    printf 'launcher deferring lines this boot: %s\n' "$(journalctl -b --no-pager -u kura.service | grep -c 'is not configured' || true)"
    systemctl show -p ActiveState -p MainPID kura | paste -sd' '
    ;;
esac
