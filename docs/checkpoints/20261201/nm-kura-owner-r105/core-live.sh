#!/bin/bash
set -euo pipefail
umask 077
export DEBIAN_FRONTEND=noninteractive
test "$(hostname)" = yofc-nm-kura-owner-r105-20261202
cd /srv/yofc-r105
test "$(dpkg --print-architecture)" = arm64
test ! -e /opt/eclipse/kura
sha256sum --strict -c core-pair.sha256
apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 -o Dpkg::Lock::Timeout=60 install -y ./kura-core.deb ./kura-networking.deb
systemctl stop kura.service kura-management-agent-v2.service
test -z "$(dpkg --audit)"
test ! -e /var/lib/kura-management-agent/nm-ownership
printf '%s\n' "$(cat /proc/sys/kernel/random/uuid)" > peer.id
/usr/sbin/kura-agent-setup authorize-kura-peer --request-id "$(cat peer.id)"
systemctl start kura-management-agent-v2.service kura.service
systemctl start kura-management-nm-writer.socket
python3 -B current-probe.py
for name in NetworkManager.service kura-management-agent-v2.service kura.service; do
  systemctl is-active "$name"
  systemctl show -p MainPID -p ControlGroup "$name"
done
main=$(systemctl show -P MainPID kura.service)
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
test "$(basename "$(readlink /proc/"$main"/exe)")" = java
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(awk '/^CapEff:/{print $2}' /proc/"$agent"/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/"$agent"/status)" = 1
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-nm-observer kura-core kura-networking network-manager openjdk-21-jre-headless
sha256sum /usr/bin/yofc-management-agent "/proc/$agent/exe" /opt/eclipse/kura/bin/gen_config_ini.sh \
    /usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar \
    /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
test ! -e /var/lib/kura-management-agent/nm-ownership
