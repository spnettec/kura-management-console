set -euo pipefail
umask 077
cd /srv/yofc-r292
phase=$1
range=$2
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum -c machine.sha256
systemctl is-active kura-dhcp named r292-upstream NetworkManager
systemctl show kura-dhcp named -p MainPID -p InvocationID
test -e /srv/yofc-r292/dhcp-client.sh
export R229_CLIENT_NS=$(ip netns exec r292-v4 readlink /proc/self/ns/net)
export R229_RESULT="/srv/yofc-r292/dhcp-$phase.txt"
test ! -e "$R229_RESULT"
ip netns exec r292-v4 busybox udhcpc -f -q -n -t 4 -T 1       -i wire4 -s /srv/yofc-r292/dhcp-client.sh -x "hostname:r292-$phase"
cat "$R229_RESULT"
grep -E "DHCPACK IP=192.0.2.${range}[0-5] " "$R229_RESULT"
for transport in udp tcp; do
    ip netns exec r292-v4 python3 dns-client.py 192.0.2.1 "$phase-v4-$transport.r289.test" 203.0.113.235 "$transport"
    ip netns exec r292-v6 python3 dns-client.py 2001:db8:235::1 "$phase-v6-$transport.r289.test" 2001:db8:ffff::235 "$transport"
done
journalctl -u r292-upstream --no-pager | grep -F "$phase-" | grep -E 'query\[(A|AAAA)\]' | tee "upstream-queries-$phase"
test "$(wc -l < "upstream-queries-$phase")" -eq 4
grep -v 'from 198.51.100.1' "upstream-queries-$phase" && exit 6
ip -n r292-v6 -d link show vlan235 | grep -F 'vlan protocol 802.1Q id 235'
ip -n r292-v4 -d link show wire4 | grep -F 'vlan protocol 802.1Q id 236'
ip -n r292-wan -d link show upstream | grep -F 'vlan protocol 802.1Q id 237'
grep -Fx 'nameserver 198.51.100.2' /etc/resolv.conf
