#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-startup-r116-20261202
test "$(stat -c %d:%i /)" = 2050:2
test "$(stat -c '%d:%i %u:%g:%a' /var/lib/kura-management-nm-writer)" = '2050:2884735 0:0:700'
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = de6fd869d7a188cb55921ea4f12e4d4261acb8726da393cd384a8f905a4cb117
cd /srv/yofc-r116
test "$(cat operation.id)" = 6dbbe339-b320-46b9-9d92-8b30a1d98325
test "$(cat /proc/sys/kernel/random/boot_id)" != 9f32ad61-6a47-4bdc-bc25-b0800b2fb5c4
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
printf 'cold-boot %s\n' "$(cat /proc/sys/kernel/random/boot_id)"
printf 'same-machine SHA-256 %s\n' "$(sha256sum /etc/machine-id | awk '{print $1}')"
stat -c 'same-system-root %d:%i' /
stat -c 'same-writer-root %d:%i %u:%g:%a' /var/lib/kura-management-nm-writer
printf 'same-operation %s\n' "$(cat operation.id)"
systemctl show kura.service kura-management-agent-v2.service NetworkManager.service kura-management-nm-observer.socket kura-management-nm-writer.socket -p Id -p ActiveState -p SubState -p UnitFileState -p MainPID
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-core kura-networking kura-management-agent kura-management-nm-observer
sha256sum /usr/bin/yofc-management-agent /usr/lib/systemd/system/kura.service /opt/eclipse/kura/bin/start_kura_background.sh /etc/kura-startup/nm-owner.jvm.args
