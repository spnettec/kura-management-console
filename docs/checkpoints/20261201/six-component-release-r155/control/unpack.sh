#!/bin/bash
set -euo pipefail
cd /srv/yofc-r155
test "$(hostname)" = yofc-six-component-release-r155-20261203
test "$(cat root)" = "$(stat -c '%d:%i' /)"
sha256sum -c machine.sha256
systemctl stop kura.service
test "$(systemctl show kura.service -p MainPID --value)" = 0
test "$(systemctl is-active kura-management-agent-v2.service)" = active
test "$(dpkg-query -W -f='${Version}' kura-wires)" = "$(dpkg-deb -f wires-before.deb Version)"
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_0.xml /var/lib/kura-management-agent-admin/{initialization,kura-peer-current,material-current}.json /etc/kura/credentials/provisioned.json > continuity.sha256
sha256sum /proc/sys/kernel/random/boot_id > kernel-boot.sha256
systemctl show --value -p InvocationID dbus > old-dbus-invocation
dpkg --unpack wires.deb
dpkg-query -W -f='${binary:Package} ${db:Status-Status} ${Version}\n' kura-wires
test "$(dpkg-query -W -f='${db:Status-Status}' kura-wires)" = unpacked
dpkg --audit
sha256sum --strict -c continuity.sha256
