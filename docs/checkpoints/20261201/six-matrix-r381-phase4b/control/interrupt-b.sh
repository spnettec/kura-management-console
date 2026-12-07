#!/bin/bash
# R381 guest, run as root, phase 4: the upgrade of one package of the subset stopped in its maintainer scripts, or
# resumed.   $1 subset key   $2 role   $3 stop | resume
#   core:                       dpkg --unpack (R362: no postinst has run; Kura's unit fence holds Kura back) -> unpacked
#   networking/gwt/deployment/wires: the sibling registry lock is held by a transient unit and the postinst gives up
#                               waiting for it (R363, R364) -> half-configured
#   agent:                      the retained upgrade prepared, then dpkg --unpack -> unpacked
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
state() { dpkg-query -W -f="$p \${db:Status-Status} \${Version}\n" "$p" 2>&1 || :; }
case "$phase" in
stop)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
    test -z "$(dpkg --audit)"
    say "== $role: the upgrade stops in its maintainer scripts (subset $subset) =="
    if test "$role" = agent; then
        if has C; then systemctl stop kura.service; say "kura stopped"; fi      # the retained upgrade of R302 runs with Kura stopped
        systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true
        init=$(python3 -c "import json; print(json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId'])")
        cp "$PWD/succ-agent.deb" agent.deb; chmod 0600 agent.deb; chown root:root agent.deb
        id=$(uuid); printf '%s\n' "$id" > maintenance.id
        sha=$(sha256sum agent.deb | cut -d' ' -f 1)
        /usr/sbin/kura-agent-setup prepare-material-kura-source-update --initialization-id "$init" --request-id "$id" --package "$PWD/agent.deb" --sha256 "$sha" > prepare-update.json
        python3 -c 'import json; r=json.load(open("prepare-update.json")); assert r["state"]=="UNKNOWN"; print("Maintenance prepared", r["requestId"])'
        rc=0; dpkg --unpack ./agent.deb > "stop-agent.dpkg" 2>&1 || rc=$?
        want=unpacked
    elif test "$role" = core; then
        systemctl stop kura.service; say "kura stopped"
        rc=0; dpkg --unpack "$PWD/succ-core.deb" > "stop-core.dpkg" 2>&1 || rc=$?
        want=unpacked
    else
        systemctl stop kura.service; say "kura stopped"
        lock=/opt/eclipse/kura/framework/sibling-install-order.lock
        # the vendor script creates the lock on first use (sibling_registry.sh); after a Core round it may be retired
        if test ! -e "$lock"; then (umask 077; set -o noclobber; : > "$lock") 2>/dev/null || test -e "$lock"; fi
        test -f "$lock" && test ! -L "$lock" && test "$(stat -c '%u:%h' -- "$lock")" = "0:1"
        systemctl stop r381-registry-lock 2>/dev/null || true; systemctl reset-failed r381-registry-lock 2>/dev/null || true
        systemd-run --unit=r381-registry-lock -- /bin/sh -ec "exec 9<$lock; flock -x 9; touch $PWD/lock-held; exec sleep 200" >/dev/null
        for attempt in $(seq 1 50); do test -e "$PWD/lock-held" && break; sleep 0.2; done
        test -f "$PWD/lock-held"; flock -nx "$lock" true && { echo "the registry lock is not held" >&2; exit 3; } || true
        say "sibling registry lock held by r381-registry-lock"
        rc=0; dpkg -i "$PWD/succ-$role.deb" > "stop-$role.dpkg" 2>&1 || rc=$?
        systemctl stop r381-registry-lock 2>/dev/null || true; unlink "$PWD/lock-held"
        want=half-configured
        say "postinst output (tail):"; grep -vE '^\(Reading database' "stop-$role.dpkg" | tail -8 | cut -c1-200 || true
    fi
    say "dpkg exit $rc; $(state)"
    if test "$want" = unpacked; then test "$rc" = 0; else test "$rc" != 0; fi     # --unpack succeeds and stops before the postinst; the addons' postinst gives up
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = "$want"
    test "$(dpkg-query -W -f='${Version}' "$p")" = "$(dpkg-deb -f "$PWD/succ-$role.deb" Version)"
    echo "audit: $(dpkg --audit | grep -c . || true) rows; names $p: $(dpkg --audit | grep -c "$p" || true)"
    dpkg --audit | cut -c1-200
    echo "kura: $(systemctl is-active kura.service); agent: $(systemctl is-active kura-management-agent-v2.service 2>/dev/null || true)"
    say "stopped as intended"
    ;;
resume)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" != installed
    say "== $role: resume =="
    # R363/R364: Main is stopped for the configure and started afterwards, so the configured payload is what Kura loads
    if has C; then systemctl stop kura.service 2>/dev/null || true; test "$(systemctl show -p MainPID --value kura)" = 0; say "kura stopped"; fi
    if test "$role" = agent; then
        # R302: the agent's postinst changes the runtime profile only with its own units and sockets stopped explicitly
        # (a boot in the unpacked state has started them again)
        systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true
        say "agent units stopped"
    fi
    rc=0; dpkg --configure "$p" > "resume-$role.dpkg" 2>&1 || rc=$?
    grep -vE '^\(Reading database' "resume-$role.dpkg" | tail -8 | cut -c1-200 || true
    say "dpkg --configure exit $rc; $(state)"
    test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
    test -z "$(dpkg --audit)"
    case "$role" in
      core) systemctl start kura.service; say "kura started" ;;
      agent)
        init=$(python3 -c "import json; print(json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId'])")
        /usr/sbin/kura-agent-setup source-update-status --initialization-id "$init" --request-id "$(cat maintenance.id)" > update-status.json || true
        cut -c1-300 update-status.json || true
        systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service 2>/dev/null || true
        say "agent units started"
        if has C; then systemctl start kura.service; say "kura started"; fi ;;
      *) systemctl start kura.service; say "kura started; state $(systemctl is-active kura.service)" ;;
    esac
    touch "upgraded-$role"
    say "== resume done =="
    ;;
*) echo "unknown phase $phase" >&2; exit 2 ;;
esac
