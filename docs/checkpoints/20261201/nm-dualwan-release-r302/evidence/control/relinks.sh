set -euo pipefail
cd /srv/yofc-r277
test "$(stat -c %d:%i /)" = "$(cat root)"
sha256sum --status -c machine.sha256
! ip -br link | grep -q y277
for item in 'y277lan r277-lan client' 'y277wan1 r277-wan1 server' 'y277wan2 r277-wan2 server'; do
    read -r link namespace peer <<< "$item"
    ip netns add "$namespace"
    ip link add "$link" mtu 1280 type veth peer name "$peer" netns "$namespace" mtu 1280
    ip -n "$namespace" link set lo up
    ip -n "$namespace" link set "$peer" up
    ip link set "$link" up
done
ip -n r277-lan addr add 192.0.2.10/24 dev client
ip -n r277-lan addr add 2001:db8:275:1::10/64 dev client
ip -n r277-wan1 addr add 198.51.100.2/27 dev server
ip -n r277-wan1 addr add 2001:db8:275:2::2/64 dev server
ip -n r277-wan2 addr add 198.51.100.66/27 dev server
ip -n r277-wan2 addr add 2001:db8:275:3::2/64 dev server
ip -n r277-lan route add 203.0.113.77/32 via 192.0.2.1 dev client
ip -n r277-lan -6 route add 2001:db8:275:ff::77/128 via 2001:db8:275:1::1 dev client
for wan in r277-wan1 r277-wan2; do
    ip -n "$wan" addr add 203.0.113.77/32 dev lo
    ip -n "$wan" addr add 2001:db8:275:ff::77/128 dev lo
done
ip -n r277-wan1 route add 192.0.2.10/32 via 198.51.100.1 dev server
ip -n r277-wan1 -6 route add 2001:db8:275:1::10/128 via 2001:db8:275:2::1 dev server
ip -n r277-wan2 route add 192.0.2.10/32 via 198.51.100.65 dev server
ip -n r277-wan2 -6 route add 2001:db8:275:1::10/128 via 2001:db8:275:3::1 dev server
ip -br link | grep -c y277
ip netns list
