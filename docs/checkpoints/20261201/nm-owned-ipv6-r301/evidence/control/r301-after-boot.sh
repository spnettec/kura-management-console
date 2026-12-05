set -euo pipefail
umask 077
cd /srv/yofc-r297
phase=${1:-p4}
test "$(hostname)" = yofc-nm-owned-r297-20261205
test "$(stat -c '%d:%i' /)" = "$(cat root)"
new=$(cat /proc/sys/kernel/random/boot_id); test "$new" != "$(cat r301-boot.id)"; echo "boot $new differs from the edit boot $(cat r301-boot.id)"
for i in $(seq 1 30); do test "$(systemctl is-active kura-dhcp)" = active && break; sleep 1; done
echo "services: $(systemctl is-active kura NetworkManager kura-management-agent-v2 kura-dhcp named r297-upstream | paste -sd' ')"
echo "== IPv6 WAN after the cold boot"; ip -6 -o addr show dev y289wan scope global
ip -6 -o addr show dev y289wan scope global | grep -F '2001:db8:237::1/64'
nmcli -g ipv6.method,ipv6.addresses connection show kura-y289wan-connection | paste -sd' '
nmcli -g ipv4.addresses connection show kura-y289wan-connection
echo "== frozen policy after boot"; echo "forward-kura v4 accept for LAN->WAN: $(nft list chain ip filter forward-kura | grep -c 'y289lan4' || true); v6 forward accept: $(nft list chain ip6 filter forward-kura | grep -c accept || true) (icmpv6 only)"; echo "ip6 nat postrouting-kura masquerade rules: $(nft list chain ip6 nat postrouting-kura | grep -c masquerade || true)"
echo "system forwarding v4 $(sysctl -n net.ipv4.ip_forward) v6 $(sysctl -n net.ipv6.conf.all.forwarding)"
ip netns exec r297-v4 busybox udhcpc -f -q -n -t 4 -T 1 -i wire4 -s /srv/yofc-r297/dhcp-client.sh -x "hostname:r301-$phase" >/dev/null 2>&1; grep -E 'DHCPACK IP=' /srv/yofc-r297/dhcp-$phase.txt 2>/dev/null || true
ip -n r297-v6 -6 route replace 2001:db8:237::1/128 via 2001:db8:235::1 dev vlan235
ip netns exec r297-v6 python3 r301-dns6.py "$phase" capture vlan235 "r301-cap-$phase" > "r301-lan-fragments-$phase.log" 2>&1 &
cap=$!
sleep 1
ip netns exec r297-v6 python3 r301-dns6.py "$phase" client > "r301-dns-client-$phase.log" 2>&1
wait "$cap"
cat "r301-dns-client-$phase.log" "r301-lan-fragments-$phase.log"
echo "fragmented IPv6 DNS after the cold boot: reassembled and answered; IPv6 WAN address restored by the persisted NM profile"
