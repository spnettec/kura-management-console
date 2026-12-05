set -euo pipefail
cd /srv/yofc-r289
test "$(cat /proc/sys/kernel/random/boot_id)" != "$(cat boot-owned.id)"
test "$(stat -c %d:%i /)" = "$(cat root)"
! ip -br link | grep -q y289
for pair in 'y289trunk r289-v6 wire6' 'y289trunk4 r289-v4 raw4' 'y289wanpar r289-wan rawup'; do
    read -r gw ns peer <<< "$pair"
    ip netns add "$ns"; ip link add "$gw" type veth peer name "$peer" netns "$ns"
    ip -n "$ns" link set lo up; ip -n "$ns" link set "$peer" up; ip link set "$gw" up
done
ip -n r289-v6 link add link wire6 name vlan235 type vlan id 235; ip -n r289-v6 addr add 2001:db8:235::20/64 dev vlan235; ip -n r289-v6 link set vlan235 up
ip -n r289-v4 link add link raw4 name wire4 type vlan id 236; ip -n r289-v4 link set wire4 up
ip -n r289-v4 link add link raw4 name edit238 type vlan id 238; ip -n r289-v4 addr add 203.0.113.20/24 dev edit238; ip -n r289-v4 link set edit238 up
ip -n r289-wan link add link rawup name upstream type vlan id 237; ip -n r289-wan link set upstream up; ip -n r289-wan addr add 198.51.100.2/24 dev upstream
for interface in y289trunk y289trunk4 y289wanpar; do udevadm trigger --type=devices --action=add --settle "/sys/class/net/$interface"; done
sleep 5
for i in $(seq 1 40); do n=$(nmcli -t -f NAME,DEVICE,STATE con show | grep -c "y289.*:activated$"); test "$n" = 4 && break; sleep 2; done
nmcli -t -f NAME,DEVICE,STATE con show | grep y289
systemd-run --unit=r289-upstream /usr/sbin/ip netns exec r289-wan /usr/sbin/dnsmasq --keep-in-foreground --no-resolv --no-hosts --bind-interfaces --listen-address=198.51.100.2 --address=/r289.test/203.0.113.235 --address=/r289.test/2001:db8:ffff::235 --log-queries --log-facility=- 2>&1 | tail -1; systemctl is-active r289-upstream
