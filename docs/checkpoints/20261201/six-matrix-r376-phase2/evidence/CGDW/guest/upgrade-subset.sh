#!/bin/bash
# R376 guest, run as root: upgrade every package of the installed subset to its successor package in one dpkg run,
# with Kura stopped, then start Kura again. Same-source successors only (release commit, higher version).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
subset=$1
has() { [[ "$subset" == *"$1"* ]]; }
cd /srv/yofc-r376
before=$(dpkg-query -W -f='${Package} ${Version}\n' kura-core kura-networking kura-management-ui kura-deployment kura-wires kura-management-agent 2>/dev/null | sort || true)
roles=()
has C && roles+=(core); has N && roles+=(networking); has G && roles+=(gwt); has D && roles+=(deployment); has W && roles+=(wires); has A && roles+=(agent)
say "== upgrade subset $subset: ${roles[*]} =="
say "before: $(printf "%s" "$before" | tr "\n" ";")"
# The product's own upgrade order (R302, R354, R367): Kura stopped, the agent stopped explicitly (its fence), Core
# alone first (an addon's Pre-Depends needs Core configured), then the addons together, then the agent.
if has C; then systemctl stop kura.service; say "kura stopped"; fi
if has A; then systemctl stop kura-management-agent-v2.service; say "agent stopped"; fi
test -z "$(dpkg --audit)"
if has C; then dpkg -i "$PWD/succ-core.deb"; fi
addons=(); has N && addons+=("$PWD/succ-networking.deb"); has G && addons+=("$PWD/succ-gwt.deb"); has D && addons+=("$PWD/succ-deployment.deb"); has W && addons+=("$PWD/succ-wires.deb")
if test "${#addons[@]}" -gt 0; then dpkg -i "${addons[@]}"; fi
if has A && has C; then
    # The retained agent upgrade of R302: a maintenance request prepared against the original initialization,
    # then dpkg, then the maintenance status must be APPLIED with the unit not started.
    init=$(python3 -c "import json; print(json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId'])")
    test ! -e /var/lib/kura-management-agent-admin/.source-update-pending.json
    cp "$PWD/succ-agent.deb" agent.deb; chmod 0600 agent.deb; chown root:root agent.deb
    dpkg --compare-versions "$(dpkg-deb -f agent.deb Version)" gt "$(dpkg-query -W -f '${Version}' kura-management-agent)"
    id=$(cat /proc/sys/kernel/random/uuid); printf '%s\n' "$id" > maintenance.id
    sha=$(sha256sum agent.deb | cut -d' ' -f 1)
    systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true
    /usr/sbin/kura-agent-setup prepare-material-kura-source-update --initialization-id "$init" --request-id "$id" --package "$PWD/agent.deb" --sha256 "$sha" > prepare-update.json
    python3 -c 'import json; r=json.load(open("prepare-update.json")); assert r["state"]=="UNKNOWN"; print("Maintenance prepared", r["requestId"])'
    dpkg -i ./agent.deb
    test -z "$(dpkg --audit)"
    /usr/sbin/kura-agent-setup source-update-status --initialization-id "$init" --request-id "$id" > update-status.json
    python3 -c 'import json; r=json.load(open("update-status.json")); assert r["state"]=="APPLIED" and r["unitStarted"] is False; print("Maintenance", r["state"], "unitStarted", r["unitStarted"])'
    say "retained agent upgrade: maintenance $id APPLIED"
elif has A; then
    # An agent-only gateway has no Kura grant, so the retained path is refused. Record what the plain path does;
    # the reading afterwards shows whether the version changed.
    cp "$PWD/succ-agent.deb" agent.deb; chmod 0600 agent.deb; chown root:root agent.deb
    systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true
    rc=0; dpkg -i ./agent.deb > agent-only-upgrade.dpkg 2>&1 || rc=$?
    say "agent-only gateway: plain dpkg -i of the newer agent exited $rc"; tail -8 agent-only-upgrade.dpkg | cut -c1-200
    test -z "$(dpkg --audit)"
    say "agent-only gateway: kura-management-agent now $(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-management-agent)"
fi
for r in "${roles[@]}"; do
    name=$(dpkg-deb -f "succ-$r.deb" Package)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$name")" = installed
    if ! has C || test "$r" != agent; then test "$(dpkg-query -W -f='${Version}' "$name")" = "$(dpkg-deb -f "succ-$r.deb" Version)"; fi
    dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' "$name"
done
touch upgraded
if has A; then systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service; say "agent started"; fi
if has C; then systemctl start kura.service; say "kura started"; fi
say "== upgrade done =="
