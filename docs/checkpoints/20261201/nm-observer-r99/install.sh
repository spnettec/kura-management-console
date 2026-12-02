#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-observer-r99-20261202
umask 077
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r99
sha256sum --strict -c inputs.sha256
test ! -e /opt/eclipse/kura
apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 install -y ./agent.deb
test -z "$(dpkg --audit)"
init=$(cat /proc/sys/kernel/random/uuid)
printf '%s\n' "$init" > initialization.id
/usr/sbin/kura-agent-setup initialize --request-id "$init"
systemctl start kura-management-agent-v2.service
for attempt in $(seq 1 30); do
  if test -S /run/kura-management-agent-runtime/control.sock; then break; fi
  sleep 1
done
python3 -B probe.py absent
systemctl show --property=Id,MainPID,ActiveState,ControlGroup kura-management-agent-v2.service NetworkManager.service
agent=$(systemctl show -p MainPID --value kura-management-agent-v2.service)
test "$(readlink /proc/"$agent"/exe)" = /usr/bin/yofc-management-agent
awk '/^Uid:|^NoNewPrivs:|^CapEff:|^CapBnd:/' "/proc/$agent/status"
cat "/proc/$agent/cgroup"
test -z "$(dpkg --verify kura-management-agent)"
sha256sum /usr/bin/yofc-management-agent "/proc/$agent/exe"
apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 install -y ./observer.deb
test -z "$(dpkg --audit)"
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-nm-observer
test -z "$(dpkg --verify kura-management-nm-observer)"
test "$(systemctl is-enabled kura-management-nm-observer.socket || :)" = disabled
test ! -e /run/kura-management-nm-observer.sock
test "$(systemctl show -p MainPID --value kura-management-agent-v2.service)" = "$agent"
