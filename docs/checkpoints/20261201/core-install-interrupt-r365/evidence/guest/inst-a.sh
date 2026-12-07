#!/bin/bash
# R365 guest, part A: the installer's dependency, download and Agent steps, then the Core dpkg -i inside a transient
# unit that is SIGKILLed (the whole cgroup) as soon as the postinst's own log shows the count-th marker line.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r365
test "$(hostname)" = yofc-core-install-interrupt-r365-20261207
test "$(findmnt -n -o PROPAGATION /run)" = shared
test ! -e /opt/eclipse/kura
marker=$1; count=$2
say() { printf '%s  %s\n' "$(date '+%H:%M:%S')" "$*"; }
dpkg -i deps-ssh.deb deps-nft.deb
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/srv/yofc-r365/empty-sources";\n' > offline-apt.conf
export APT_CONFIG="$PWD/offline-apt.conf" FILES=http://127.0.0.1:18188
systemd-run --unit=r365-packages --working-directory="$PWD" -- python3 -m http.server 18188 --bind 127.0.0.1 --directory /srv/yofc-r365 >/dev/null
sha() { sha256sum "$1.deb" | cut -d' ' -f1; }
export AGENT_SHA=$(sha agent) CORE_SHA=$(sha core)
export CORE_URL="$FILES/packages/$CORE_SHA.deb" AGENT_URL="$FILES/packages/$AGENT_SHA.deb"
export ADDON_SHAS="$(sha networking),$(sha gwt),$(sha deployment),$(sha wires)"
say "[1/5] apt dependencies"
apt-get update -qq
apt-get install -y -qq python3 libssl3 gpsd openjdk-21-jre-headless dnsmasq-base isc-dhcp-client bind9-utils
say "[2/5] download debs, verify sha256"
install -d -m 0700 /tmp/e2e/debs
packages=(kura-management-agent kura-core); hashes=("$AGENT_SHA" "$CORE_SHA"); urls=("$AGENT_URL" "$CORE_URL")
IFS=, read -r -a addon_hashes <<< "$ADDON_SHAS"
packages+=(kura-networking kura-management-ui kura-deployment kura-wires); hashes+=("${addon_hashes[@]}")
for sha in "${addon_hashes[@]}"; do urls+=("$FILES/packages/$sha.deb"); done
for i in "${!packages[@]}"; do
    deb="/tmp/e2e/debs/${packages[i]}.deb"
    curl -fsS -m 900 -o "$deb" "${urls[i]}"
    printf '%s  %s\n' "${hashes[i]}" "$deb" | sha256sum --strict -c -
    test "$(dpkg-deb -f "$deb" Package)" = "${packages[i]}"
done
say "[3/5] install the Agent package (the installer installs Core right after it)"
apt-get install -y -qq /tmp/e2e/debs/kura-management-agent.deb > "$PWD/agent-install.log" 2>&1
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-agent)" = installed
say "starting the Core install as a transient unit; the whole cgroup is killed at the $count-th '$marker' line of the installer log"
touch "$PWD/install-started"; sleep 1
systemd-run --unit=r365-core-install --setenv=DEBIAN_FRONTEND=noninteractive --working-directory=/tmp/e2e/debs -- /usr/bin/dpkg -i /tmp/e2e/debs/kura-core.deb >/dev/null
date '+%T' > "$PWD/install-unit-started"
log=
for attempt in $(seq 1 1800); do
    for f in $(find /var/log -name 'kura_core_install_*.log' -newer "$PWD/install-started" 2>/dev/null); do
        if test "$(grep -c "^$marker install" "$f" 2>/dev/null || true)" -ge "$count"; then log=$f; break; fi
    done
    if test -n "$log"; then break; fi
    if ! systemctl is-active --quiet r365-core-install 2>/dev/null; then echo "the install unit ended before the marker appeared" >&2; exit 5; fi
    sleep 0.1
done
test -n "$log"
date '+%T.%N' > "$PWD/kill-time"
systemctl kill --kill-who=all --signal=KILL r365-core-install.service
for attempt in $(seq 1 50); do systemctl is-active --quiet r365-core-install 2>/dev/null || break; sleep 0.2; done
say "unit after the kill: $(systemctl show -p ActiveState -p SubState -p Result -p MainPID -p ExecMainCode r365-core-install | paste -sd' ')"
echo "$log" > "$PWD/installer-log-path"; cp "$log" "$PWD/installer-log-at-the-kill"
echo "installer log: $log (lines at the kill: $(wc -l < "$log"))"
echo "--- phase lines of the installer log:"
grep -n "^INSTALLER\|^PREPARED\|^READY\|^CONFIGURED" "$log" | cut -c1-120
echo "--- its last lines at the kill:"; tail -4 "$log" | cut -c1-200
echo "--- package state right after the kill:"
dpkg-query -W -f='kura-core ${db:Status-Abbrev} ${db:Status-Status} ${Version}\n' kura-core
dpkg --audit 2>&1 | cut -c1-200
echo "dpkg processes left: $(pgrep -c dpkg || true)"
