#!/bin/bash
# R376 guest, run as root, phase 3: purge one package of the installed subset (the others stay), or install it
# again from the staged release package.   $1 subset key   $2 role   $3 purge | reinstall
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
purge)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
    say "== purge $p (subset $subset) =="
    # R353 / R360: Kura is stopped for a Kura package; the agent's own units are stopped for the agent package.
    if test "$role" = agent; then
        # The retained agent removal (R145-R147): a removal ticket prepared against the original initialization and
        # the installed package, the agent units stopped, Kura stopped when the agent has a local Kura peer.
        if has C; then systemctl stop kura.service; fi
        systemctl disable --now kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true
        init=$(python3 -c "import json; print(json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId'])")
        cp "$PWD/agent.deb" removal.deb; chmod 0600 removal.deb; chown root:root removal.deb
        sha=$(sha256sum removal.deb | cut -d' ' -f 1); id=$(uuid); printf '%s\n' "$id" > removal.id
        if has C; then action=prepare-retained-local-peer-removal; else action=prepare-retained-removal; fi
        /usr/sbin/kura-agent-setup "$action" --request-id "$id" --initialization-id "$init" --package "$PWD/removal.deb" --sha256 "$sha" > prepare-removal.json
        python3 -c 'import json,sys; r=json.load(open("prepare-removal.json")); print("Removal prepared:", {k: r.get(k) for k in ("phase", "requestId", "unitStarted")})'
        /usr/sbin/kura-agent-setup retained-removal-status --request-id "$id" --initialization-id "$init" > removal-status-prepared.json
        cut -c1-300 removal-status-prepared.json || true
    else
        systemctl stop kura.service
    fi
    rc=0; dpkg --purge "$p" > "purge-$role.dpkg" 2>&1 || rc=$?
    grep -vE '^\(Reading database' "purge-$role.dpkg" | tail -12 | cut -c1-200 || true
    say "dpkg --purge $p exit $rc; $(state)"
    test "$rc" = 0
    ! dpkg-query -W "$p" 2>/dev/null
    test -z "$(dpkg --audit)"
    if test "$role" = agent; then say "the agent package and its setup tool are gone; the removal ticket is read again by the reinstall"; fi
    say "purged; audit empty"
    ;;
reinstall)
    ! dpkg-query -W "$p" 2>/dev/null
    say "== reinstall $p from the staged release package =="
    if has C && test "$role" != core; then systemctl stop kura.service; fi     # Kura packages and the retained agent reinstall: Kura stopped
    if test "$role" = agent; then systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>/dev/null || true; fi
    rc=0; dpkg -i "$role.deb" > "reinstall-$role.dpkg" 2>&1 || rc=$?
    grep -vE '^\(Reading database' "reinstall-$role.dpkg" | tail -12 | cut -c1-200 || true
    say "dpkg -i $role.deb exit $rc; $(state)"
    test "$rc" = 0
    test "$(dpkg-query -W -f='${db:Status-Status}' "$p")" = installed
    test "$(dpkg-query -W -f='${Version}' "$p")" = "$(dpkg-deb -f "$role.deb" Version)"
    test -z "$(dpkg --audit)"
    case "$role" in
      core) systemctl start kura.service; say "kura started" ;;
      agent)
        if test -e /var/lib/kura-management-agent-admin/initialization.json; then
            say "the agent's initialization record survived the purge"
        else
            # A purge removes the agent's state: the reinstalled agent needs the first-install initialization again.
            has C && recovery_status=$(curl --fail --silent --show-error --retry 8 --retry-connrefused --max-time 3 --noproxy '*' --cacert /etc/kura/recovery-tls/server.crt -o /dev/null -w '%{http_code}' https://localhost:9443/)
            initialization_id=$(uuid)
            python3 "$SETUP" initialize --request-id "$initialization_id"
            if has C; then
                systemctl stop kura.service kura-management-agent-v2.service 2>/dev/null || true
                python3 "$SETUP" authorize-kura-peer --request-id "$(uuid)"
                python3 "$SETUP" authorize-enrollment-reader --request-id "$(uuid)"
                python3 "$SETUP" authorize-kura-remote-switch --request-id "$(uuid)" --initialization-id "$initialization_id"
                systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
            fi
            say "the purge had removed the agent state; initialized again as on first install"
        fi
        # the retained removal disabled the units; as on first install the reinstalled agent is enabled and started
        systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service 2>/dev/null || systemctl start kura-management-agent-v2.service
        say "agent enabled and started: $(systemctl is-enabled kura-management-agent-v2.service 2>/dev/null) $(systemctl is-active kura-management-agent-v2.service)"
        if has C; then systemctl start kura.service; say "kura started"; fi ;;
      *) systemctl start kura.service; say "kura started" ;;
    esac
    say "== reinstall done =="
    ;;
*) echo "unknown phase $phase" >&2; exit 2 ;;
esac
