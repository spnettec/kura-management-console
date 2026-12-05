#!/bin/bash
set -euo pipefail
cd /srv/yofc-r296
test "$(stat -c %d:%i /)" = "$(cat root)"
test "$(cat /proc/sys/kernel/random/boot_id)" != "$(cat boot-before)"
! dpkg-query -W kura-artemis 2>/dev/null
test ! -e /opt/eclipse/kura/siblings/artemis
test -z "$(dpkg --audit)"
echo "PID1 started $(ps -o lstart= -p 1)"
systemctl show -p MainPID,InvocationID kura
