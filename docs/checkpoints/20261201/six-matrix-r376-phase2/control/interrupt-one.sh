#!/bin/bash
# R376 guest, run as root, phase 4: the upgrade of one package of the subset stopped after unpack (R362's point:
# no postinst has run), or resumed.   $1 subset key   $2 role   $3 unpack | resume
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
uuid() { cat /proc/sys/kernel/random/uuid; }
SETUP=/usr/lib/kura-management-agent/runtime_setup.py
subset=$1; role=$2; phase=$3
has() { [[ "$subset" == *"$1"* ]]; }
pkg() { case "$1" in core) echo kura-core;; networking) echo kura-networking;; gwt) echo kura-management-ui;; deployment) echo kura-deployment;; wires) echo kura-wires;; agent) echo kura-management-agent;; esac; }
p=$(pkg "$role")
cd /srv/yofc-r376
case "$phase" in
unpack)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
    say "== unpack $p (subset $subset): the upgrade stops before the postinst =="
    if test "$role" = agent; then
        systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true
        init=$(python3 -c "import json; print(json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId'])")
        cp "$PWD/succ-agent.deb" agent.deb; chmod 0600 agent.deb; chown root:root agent.deb
        id=$(cat /proc/sys/kernel/random/uuid); printf '%s\n' "$id" > maintenance.id
        sha=$(sha256sum agent.deb | cut -d' ' -f 1)
        /usr/sbin/kura-agent-setup prepare-material-kura-source-update --initialization-id "$init" --request-id "$id" --package "$PWD/agent.deb" --sha256 "$sha" > prepare-update.json
        python3 -c 'import json; r=json.load(open("prepare-update.json")); assert r["state"]=="UNKNOWN"; print("Maintenance prepared", r["requestId"])'
        deb=./agent.deb
    else
        systemctl stop kura.service
        deb="$PWD/succ-$role.deb"
    fi
    rc=0; dpkg --unpack "$deb" > "unpack-$role.dpkg" 2>&1 || rc=$?
    grep -vE '^\(Reading database' "unpack-$role.dpkg" | tail -8 | cut -c1-200 || true
    say "dpkg --unpack exit $rc; $(dpkg-query -W -f="$p \${db:Status-Status} \${Version}\n" "$p")"
    test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = unpacked
    test "$(dpkg-query -W -f='${Version}' "$p")" = "$(dpkg-deb -f "$deb" Version)"
    say "audit: $(dpkg --audit | grep -c . || true) rows"
    ;;
resume)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = unpacked
    say "== resume $p: dpkg --configure =="
    rc=0; dpkg --configure "$p" > "resume-$role.dpkg" 2>&1 || rc=$?
    grep -vE '^\(Reading database' "resume-$role.dpkg" | tail -8 | cut -c1-200 || true
    say "dpkg --configure exit $rc; $(dpkg-query -W -f="$p \${db:Status-Status} \${Version}\n" "$p")"
    test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
    test -z "$(dpkg --audit)"
    case "$role" in
      core) systemctl start kura.service; say "kura started" ;;
      agent)
        init=$(python3 -c "import json; print(json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId'])")
        /usr/sbin/kura-agent-setup source-update-status --initialization-id "$init" --request-id "$(cat maintenance.id)" > update-status.json || true
        cat update-status.json | cut -c1-300 || true
        systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service 2>/dev/null || true
        say "agent units started" ;;
      *) say "Kura state: $(systemctl is-active kura.service)" ;;
    esac
    touch "upgraded-$role"
    say "== resume done =="
    ;;
*) echo "unknown phase $phase" >&2; exit 2 ;;
esac
