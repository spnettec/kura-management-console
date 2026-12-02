#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
test "$(stat -c '%d:%i' /)" = 2050:2
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884301
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = "$1"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$2"
cd /srv/yofc-r128
test "$(cat operation.id)" = dd550f7f-6ca7-4fbd-97a3-ee8b456aaeb0
test "$(cat matrix-operation.id)" = ccac49d2-b2b7-4b33-a27a-1157ef590ebe
sha256sum --strict -c evidence/cold-original.sha256
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
printf 'R128 original system Root, writer Root, boot and operation pair verified %s\n' "$2"
