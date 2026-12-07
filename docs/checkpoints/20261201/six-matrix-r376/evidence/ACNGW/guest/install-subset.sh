#!/bin/bash
# R376 guest, run as root: install one dependency-closed subset of the six release packages, then the same
# initialization and start steps as the four-gateway installer (vm-install.sh), reduced to what the subset contains.
#   $1  subset key: "A" alone, or "C" followed by any of N (networking), G (GWT), D (deployment), W (wires), with an
#       optional leading A (agent). Example: "ACND" = agent, Core, Networking, Deployment.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
uuid() { cat /proc/sys/kernel/random/uuid; }
SETUP=/usr/lib/kura-management-agent/runtime_setup.py
subset=$1
has() { [[ "$subset" == *"$1"* ]]; }
cd /srv/yofc-r376
say "== R376 subset $subset =="
say "[1/5] apt dependencies and the two pinned dependency packages"
apt-get update -qq
apt-get install -y -qq python3 libssl3 gpsd openjdk-21-jre-headless dnsmasq-base isc-dhcp-client bind9-utils
dpkg -i deps-ssh.deb deps-nft.deb
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r376/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf"

say "[2/5] verify the pinned packages"
check() { printf '%s  %s\n' "$2" "$1" | sha256sum --strict -c -; }
check core.deb "$CORE_SHA"; check agent.deb "$AGENT_SHA"; check networking.deb "$NETWORKING_SHA"
check gwt.deb "$GWT_SHA"; check deployment.deb "$DEPLOYMENT_SHA"; check wires.deb "$WIRES_SHA"

say "[3/5] install the subset"
order=()
has A && order+=(agent)
has C && order+=(core)
has N && order+=(networking)
has G && order+=(gwt)
has D && order+=(deployment)
has W && order+=(wires)
for role in "${order[@]}"; do
    apt-get install -y -qq "$PWD/$role.deb"
    name=$(dpkg-deb -f "$role.deb" Package)
    test "$(dpkg-query -W -f='${db:Status-Status}' "$name")" = installed
    test "$(dpkg-query -W -f='${Version}' "$name")" = "$(dpkg-deb -f "$role.deb" Version)"
    dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' "$name"
done
test -z "$(dpkg --audit)"
if has C; then
    recovery_status=$(curl --fail --silent --show-error --retry 8 --retry-connrefused --max-time 3 \
        --noproxy '*' --cacert /etc/kura/recovery-tls/server.crt -o /dev/null -w '%{http_code}' https://localhost:9443/)
    test "$recovery_status" = 200
    systemctl is-active --quiet kura-key-recovery.service
    say "recovery TLS $recovery_status; key recovery service active"
fi

say "[4/5] agent initialization"
if has A; then
    if has C; then
        systemctl stop kura.service kura-management-agent-v2.service 2>/dev/null || true
        initialization_id=$(uuid)
        python3 "$SETUP" initialize --request-id "$initialization_id"
        systemctl stop kura.service kura-management-agent-v2.service 2>/dev/null || true
        python3 "$SETUP" authorize-kura-peer --request-id "$(uuid)"
        python3 "$SETUP" authorize-enrollment-reader --request-id "$(uuid)"
        python3 "$SETUP" authorize-kura-remote-switch --request-id "$(uuid)" --initialization-id "$initialization_id"
        systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
    else
        # The agent alone on a gateway without Kura: only the local initialization exists here.
        rc=0; python3 "$SETUP" initialize --request-id "$(uuid)" || rc=$?
        say "agent-only initialize exit $rc"
    fi
fi

say "[5/5] enable the local agent at boot and start Kura"
if has A; then systemctl enable --now kura-management-agent-v2.service; fi
if has C; then systemctl start kura.service; fi
sleep 3
if has A; then say "agent $(systemctl is-active kura-management-agent-v2.service)"; fi
if has C; then say "kura $(systemctl is-active kura.service)"; fi
say "== install done =="
