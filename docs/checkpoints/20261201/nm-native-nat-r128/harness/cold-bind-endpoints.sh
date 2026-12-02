#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
cd /srv/yofc-r128
bash bind-packet-peers.sh
bash packet-wire-destination.sh
target=198.18.128.8
ip -n r128-lan address add 192.0.2.20/24 dev peer
ip -n r128-lan route add "$target/32" via 192.0.2.12
ip -n r128-wan-a address add 198.51.100.20/24 dev peer
ip -n r128-wan-b address add 203.0.113.20/24 dev peer
ip -n r128-wan-a address add "$target/32" dev lo
ip -n r128-wan-b address add "$target/32" dev lo
test "$(ip -j route show "$target/32" | python3 -c 'import json,sys; print([r["metric"] for r in json.load(sys.stdin)])')" = '[110, 220]'
ip -j route show "$target/32"
