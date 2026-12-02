#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
cd /srv/yofc-r128
target=198.18.128.8
test -s matrix-operation.id
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 1
test "$(ip route get "$target" | head -1 | awk '{for(i=1;i<=NF;i++) if($i=="dev") print $(i+1)}')" = "$(cat primary)"
for role in lan wan-a wan-b; do
    ns="r128-$role"
    test "$(ip -n "$ns" -o link show peer | wc -l)" = 1
    test -z "$(ip -n "$ns" -4 address show dev peer)"
done
ip -n r128-lan address add 192.0.2.20/24 dev peer
ip -n r128-lan route add "$target/32" via 192.0.2.12
ip -n r128-wan-a address add 198.51.100.20/24 dev peer
ip -n r128-wan-b address add 203.0.113.20/24 dev peer
ip -n r128-wan-a address add "$target/32" dev lo
ip -n r128-wan-b address add "$target/32" dev lo
nmcli connection modify uuid "$(cat wan.profile)" +ipv4.routes "$target/32 198.51.100.20 110"
nmcli connection modify uuid "$(cat wan-b.profile)" +ipv4.routes "$target/32 203.0.113.20 220"
nmcli --wait 20 device reapply "$(cat wan)"
nmcli --wait 20 device reapply "$(cat wan-b)"
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
ip -j route show "$target/32"
for role in lan wan-a wan-b; do
    ip -n "r128-$role" -j -4 addr
done
