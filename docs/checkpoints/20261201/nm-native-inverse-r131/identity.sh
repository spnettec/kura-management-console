#!/bin/bash
set -euo pipefail
cd /srv/yofc-r130
test "$(hostname)" = yofc-nm-native-retirement-r130-20261202
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = 897404bb2a694e2df996e51f7e816d953821b80bca2ebe847a37ed213e2ac8e2
test "$(stat -c '%d:%i' /)" = 2050:2
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884298
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test "$(cat operation.id)" = 5721ad94-fcaa-44b6-98f9-001e6f173b94
test "$(cat matrix-operation.id)" = 3deef433-a9a2-4987-91ad-98ff5f489fa4
sha256sum --strict -c evidence/retirement-source.sha256
echo '2363e231e46d8c2b4c1556be01e11649067469e8d67465e7eb2a4009582544ea  /var/lib/kura-management-nm-writer/nm-ownership/retirement.json' | sha256sum --strict -c -
