set -euo pipefail
cd /srv/yofc-r292
phase=$1
for t in $(seq 1 45); do
    dhcp=$(systemctl show -p MainPID --value kura-dhcp)
    if test "$dhcp" -gt 1 && grep -q '192.0.2.110,192.0.2.115' "/proc/$dhcp/root/run/kura-dhcp-config.conf" &&
        ss -ltnp "( sport = :53 )" | grep -F '[2001:db8:235::1]:53' >/dev/null &&
        ss -ltnp "( sport = :53 )" | grep -F '192.0.2.1:53' >/dev/null; then break; fi
    sleep 1
done
test "$dhcp" -gt 1
grep -E '^dhcp-(option|range)' "/proc/$dhcp/root/run/kura-dhcp-config.conf"
grep -F '192.0.2.110,192.0.2.115' "/proc/$dhcp/root/run/kura-dhcp-config.conf"
grep -F ',6,192.0.2.1' "/proc/$dhcp/root/run/kura-dhcp-config.conf"
grep -F ',3,192.0.2.1' "/proc/$dhcp/root/run/kura-dhcp-config.conf"
ss -H -ltnp "( sport = :53 )" | awk '{print $4}' | sort -u | tee "listeners-$phase.txt"
test "$(wc -l < "listeners-$phase.txt")" = 2
grep -Fx '192.0.2.1:53' "listeners-$phase.txt"
grep -Fx '[2001:db8:235::1]:53' "listeners-$phase.txt"
ip -j route show default
ip -6 -j route show default
