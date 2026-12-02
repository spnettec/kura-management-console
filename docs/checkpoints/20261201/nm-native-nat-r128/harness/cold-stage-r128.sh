#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
cd /srv/yofc-r128
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 1
cfg=/etc/sysctl.d/90-yofc-r128-owned-ipv4-forward.conf
test ! -e "$cfg"
printf '# System-owned IPv4 forwarding in the R128 isolated fixture\nnet.ipv4.ip_forward=1\n' >"$cfg"
chmod 644 "$cfg"
sha256sum "$cfg"
writer=/var/lib/kura-management-nm-writer
handover=$(cat operation.id)
matrix=$(cat matrix-operation.id)
sha256sum "$writer/nm-ownership/$handover.lease.json" "$writer/nm/nat-confirmed.json" "$writer/nm/history/$matrix.receipt.json" >evidence/cold-original.sha256
cat evidence/cold-original.sha256
ip -j route show 198.18.128.8/32
nft -j -a -p list table inet yofc_nm | cmp - evidence/packets-run-3/after-table.json
