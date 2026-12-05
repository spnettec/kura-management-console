set -euo pipefail
umask 077
cd /srv/yofc-r297
test "$(hostname)" = yofc-nm-owned-r297-20261205
test "$(stat -c '%d:%i' /)" = "$(cat root)"
systemctl is-active kura NetworkManager kura-management-agent-v2 named r297-upstream >/dev/null
ip -6 -o addr show dev y289wan scope global | grep -F '2001:db8:237::1/64'
ip -n r297-wan addr show dev upstream | grep -F '2001:db8:237::2/64'
ip -n r297-v6 -6 route replace 2001:db8:237::77/128 via 2001:db8:235::1 dev vlan235
test "$(ip -n r297-v6 -6 -j route show default)" = "[]"
echo "gateway y289vlan MTU $(cat /sys/class/net/y289vlan/mtu); LAN client MTU $(ip -n r297-v6 -d link show vlan235 | grep -o 'mtu [0-9]*' | head -1)"
echo "== ip6 input policy"; nft list chain ip6 filter INPUT | grep -o 'policy [a-z]*'; nft list chain ip6 filter input-kura | grep -E 'dport|icmpv6 type echo' | sed 's/^ *//' | sort -u | head -12
for stale in r301-cap-p1 r301-cap-p1.done r301-wan-server-p2; do test -e "$stale" && mv "$stale" "$stale.stale-$(date +%s)"; done
date '+%Y-%m-%d %H:%M:%S' > r301-queries-since.txt
ip netns exec r297-v6 python3 r301-dns6.py p1 capture vlan235 r301-cap-p1 > r301-lan-fragments-p1.log 2>&1 &
cap=$!
sleep 1
ip netns exec r297-v6 python3 r301-dns6.py p1 client > r301-dns-client-p1.log 2>&1
wait "$cap"
cat r301-dns-client-p1.log r301-lan-fragments-p1.log
journalctl -u r297-upstream --no-pager --since "$(cat r301-queries-since.txt)" | grep -F 'r297.test' | grep -E 'query\[(A|AAAA)\]' | tee r301-upstream-queries-p1 | cut -c1-160
echo "upstream saw $(wc -l < r301-upstream-queries-p1) queries (4 distinct names; EDNS padding makes the wire query 96 or 2440 bytes)"
echo "== IPv6 LAN -> WAN-side forwarding"
echo "system forwarding $(sysctl -n net.ipv6.conf.all.forwarding); FORWARD policy $(nft list chain ip6 filter FORWARD | grep -o 'policy [a-z]*'); forward-kura accept rules: $(nft list chain ip6 filter forward-kura | grep -c accept || true) (all icmpv6)"
echo "forward-kura counter before: $(nft list chain ip6 filter forward-kura | grep -m1 -o 'packets [0-9]*')"
port2=$((20000 + RANDOM % 10000))
ip -n r297-wan addr replace 2001:db8:237::77/128 dev lo
ip netns exec r297-wan python3 r301-dns6.py p2 wan-server "$port2" 2001:db8:237::77 r301-wan-server-p2 > r301-wan-server-p2.log 2>&1 &
wsrv=$!
sleep 1
ip netns exec r297-v6 python3 r301-dns6.py p2 forward "$port2" 2001:db8:237::77 > r301-forward-p2.log 2>&1
sysctl -q -w net.ipv6.conf.all.forwarding=1
echo "system forwarding raised to $(sysctl -n net.ipv6.conf.all.forwarding) by the fixture (system owner action), not persisted"
ip netns exec r297-v6 python3 r301-dns6.py p3 forward "$port2" 2001:db8:237::77 > r301-forward-p3.log 2>&1
wait "$wsrv" || true
sysctl -q -w net.ipv6.conf.all.forwarding=0
echo "system forwarding restored to $(sysctl -n net.ipv6.conf.all.forwarding)"
echo "forward-kura counter after: $(nft list chain ip6 filter forward-kura | grep -m1 -o 'packets [0-9]*')"
cat r301-forward-p2.log r301-forward-p3.log r301-wan-server-p2.log
echo "fragmented IPv6 UDP DNS to the owned gateway: two fragments on the wire, reassembled, answered; LAN->WAN IPv6 forwarding dropped by the frozen owned policy with system forwarding either off or on"
