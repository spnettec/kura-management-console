#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
cd /srv/yofc-r128
while read -r role native mac; do
    test "$(cat /sys/class/net/"$native"/address)" = "$mac"
    ip link set dev "wire-$role" address "$mac"
    ip -br link show dev "wire-$role"
done <links.tsv
