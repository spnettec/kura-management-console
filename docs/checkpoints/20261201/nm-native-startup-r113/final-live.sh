#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-startup-r113-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = af9e47dc-b105-41f8-b66d-58ef6d971d3d
cd /srv/yofc-r113
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test ! -e /var/lib/kura-management-nm-writer
test ! -e /var/lib/kura-management-agent/nm-ownership
test ! -e /etc/kura-startup/nm-native-ownership-profile.json
test ! -e /etc/kura/network-owner-agent
test ! -e /etc/kura/firewall-owner-agent
test ! -e operation.id
printf 'Writer Root, custody markers and turnover operation absent\n'
test "$(systemctl show -P MainPID kura-management-agent-v2.service)" = 0
test "$(systemctl show -P MainPID NetworkManager.service)" -gt 0
systemctl show kura.service kura-management-agent-v2.service NetworkManager.service --property=Id,MainPID,ActiveState,SubState,Result,ExecMainStatus
main=$(systemctl show -P MainPID kura.service)
test "$(basename "$(readlink /proc/"$main"/exe)")" = java
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
printf 'Core Main holds the installed writer lease\n'
tr '\0' '\n' </proc/"$main"/cmdline | grep -Fx '@/etc/kura-startup/nm-owner.jvm.args'
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
printf 'NetworkManager checkpoints zero and original primary route exact\n'
stat -c 'System Root %d:%i' /
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-nm-observer kura-core kura-networking network-manager openjdk-21-jre-headless
sha256sum /usr/bin/yofc-management-agent /opt/eclipse/kura/bin/gen_config_ini.sh \
    /usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar \
    /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar \
    /etc/systemd/system/kura.service.d/60-yofc-native-nm-source.conf
