set -uo pipefail
# R292 owned-mode packet probe after a real boot: DHCP lease attempt (expected to fail: managed DHCP has no boot owner in owned mode), then dual-stack UDP/TCP DNS.
umask 077
cd /srv/yofc-r292
phase=$1
test "$(stat -c '%d:%i' /)" = "$(cat root)"
echo "boot $(cat /proc/sys/kernel/random/boot_id) same-root"
systemctl show kura-dhcp named r292-upstream NetworkManager kura -p Id -p ActiveState -p MainPID | paste -sd' ' | sed 's/Id=/\nId=/g'
ss -H -ltnp '( sport = :53 )' | awk '{print $4}' | sort -u | paste -sd' '; echo " <- :53 listeners"
export R229_CLIENT_NS=$(ip netns exec r292-v4 readlink /proc/self/ns/net)
export R229_RESULT="/srv/yofc-r292/dhcp-$phase.txt"
rm -f "$R229_RESULT"
set +e
ip netns exec r292-v4 busybox udhcpc -f -q -n -t 4 -T 1 -i wire4 -s /srv/yofc-r292/dhcp-client.sh -x "hostname:r292-$phase" 2>&1 | tail -3
echo "dhcp-probe rc=${PIPESTATUS[0]} leases=$(test -e "$R229_RESULT" && wc -l < "$R229_RESULT" || echo 0)"
set -e
for transport in udp tcp; do
    ip netns exec r292-v4 python3 dns-client.py 192.0.2.1 "$phase-v4-$transport.r289.test" 203.0.113.235 "$transport"
    ip netns exec r292-v6 python3 dns-client.py 2001:db8:235::1 "$phase-v6-$transport.r289.test" 2001:db8:ffff::235 "$transport"
done
journalctl -u r292-upstream --no-pager | grep -F "$phase-" | grep -E 'query\[(A|AAAA)\]' | tee "upstream-queries-$phase"
echo "upstream queries=$(wc -l < "upstream-queries-$phase") from-wan=$(grep -c 'from 198.51.100.1' "upstream-queries-$phase")"
ip -n r292-v6 -d link show vlan235 | grep -F 'vlan protocol 802.1Q id 235'
ip -n r292-v4 -d link show wire4 | grep -F 'vlan protocol 802.1Q id 236'
ip -n r292-wan -d link show upstream | grep -F 'vlan protocol 802.1Q id 237'
grep -Fx 'nameserver 198.51.100.2' /etc/resolv.conf
echo "refused=$(journalctl -b --no-pager | grep -c 'startup refused')"
