set -euo pipefail
umask 077
cd /srv/yofc-r297
test "$(stat -c '%d:%i' /)" = "$(cat root)"
systemctl is-active kura NetworkManager kura-management-agent-v2 kura-dhcp named
test "$(ip -n r297-v4 -j route show default)" = "[]"; test "$(ip -n r297-wan -j route show default)" = "[]"
# Fixture endpoints for the fragment proof (specific routes only; no default route appears in either namespace).
ip -n r297-v4 addr add 192.0.2.10/24 dev wire4 2>/dev/null || true
ip -n r297-wan addr add 198.51.100.20/32 dev lo 2>/dev/null || true
ip -n r297-v4 route replace 198.51.100.20/32 via 192.0.2.1 dev wire4
ip -n r297-wan route replace 192.0.2.10/32 via 198.51.100.1 dev upstream
ip netns exec r297-v4 busybox arping -c 1 -w 3 -I wire4 192.0.2.1 | sed -n 2p
iptables -t nat -S postrouting-kura 2>/dev/null | grep -c MASQUERADE || nft list ruleset | grep -c masquerade || true
nft list table inet yofc_nm 2>/dev/null | grep -c masquerade || true
port=$((20000 + RANDOM % 10000)); phase="$1"
ip netns exec r297-wan python3 /srv/yofc-r297/owned-fragments.py "$phase" capture upstream "cap-wan-$phase" > "wan-fragments-$phase.log" 2>&1 &
cap=$!
ip netns exec r297-wan python3 /srv/yofc-r297/owned-fragments.py "$phase" server "$port" 198.51.100.1 "server-$phase" > "udp-server-$phase.log" 2>&1 &
srv=$!
sleep 1
ip netns exec r297-v4 python3 /srv/yofc-r297/owned-fragments.py "$phase" client "$port" > "udp-client-$phase.log" 2>&1
wait "$srv"; wait "$cap"
cat "udp-client-$phase.log" "udp-server-$phase.log" "wan-fragments-$phase.log"
# Per-namespace /proc/net/snmp is not maintained for veth namespaces here (empty diffs), so the proof relies on
# the WAN-side capture (two fragments, translated source) and the intact reassembled datagram at the peer.
echo "fragmented UDP through the owned NAT: translated source, fragments forwarded, reassembly at the WAN peer"
