#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-nat-r124-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(stat -c '%d:%i' /)" = 2050:2
cd /srv/yofc-r124
writer=/var/lib/kura-management-nm-writer
test "$(stat -c '%d:%i' "$writer")" = 2050:2884875
test "$(cat operation.id)" = 8bb43147-4c86-47ed-9205-ae7fcf3ca30d
test ! -e "$writer/nm/transaction.json"
sha256sum -c <<'SUMS'
867928ecd8709bfeceafb0ecb07a76b30a00db27f8e80cfbf83757bbb829a5bf  /var/lib/kura-management-nm-writer/nm-ownership/8bb43147-4c86-47ed-9205-ae7fcf3ca30d.lease.json
68c285639e0b64eb791c5e78982f822efcbc2f5c98d7f5dfa1c7fd54f3823738  /var/lib/kura-management-nm-writer/nm/nat-confirmed.json
516d6f24acb8aedc9a3e72cb32435705801498805cdf3728d1a4501018025597  /var/lib/kura-management-nm-writer/nm/history/a5fb502d-13d2-4c91-a2b0-0eb362bce589.receipt.json
abab179f0c4fcb48762bfc00d48a408c45262a0576b90ed5dfb67452a28cb9ae  /var/lib/kura-management-nm-writer/nm/history/052f8f6d-946c-48a8-a3fa-f6a178eda1c9.receipt.json
SUMS
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
