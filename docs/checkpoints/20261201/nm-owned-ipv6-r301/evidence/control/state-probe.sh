set -uo pipefail
cd /srv/yofc-r297
echo "== devices"; ip -br addr | grep -v '^lo'
echo "== y289wan profile"; p=$(nmcli -g GENERAL.CON-UUID device show y289wan); nmcli -g connection.id,802-3-ethernet.mac-address,ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.route-metric,ipv4.dns-priority,ipv6.method,ipv6.addresses,ipv6.gateway,ipv6.route-metric,ipv6.dns-priority,ipv6.addr-gen-mode connection show "$p" | paste -sd' '
echo "== y289vlan profile"; p=$(nmcli -g GENERAL.CON-UUID device show y289vlan); nmcli -g connection.id,ipv4.method,ipv4.addresses,ipv6.method,ipv6.addresses,ipv6.gateway connection show "$p" | paste -sd' '
echo "== y289lan4 profile"; p=$(nmcli -g GENERAL.CON-UUID device show y289lan4); nmcli -g connection.id,ipv4.method,ipv4.addresses,ipv6.method,ipv6.addresses connection show "$p" | paste -sd' '
echo "== tables"; nft list tables
echo "== ip6 nat"; nft list table ip6 nat
echo "== inet yofc_nm"; nft list table inet yofc_nm 2>&1 | head -30
echo "== ip6 filter forward"; nft list table ip6 filter 2>/dev/null | grep -E 'chain forward|policy|jump|kura' | head -30
echo "== sysctl"; sysctl -n net.ipv4.ip_forward net.ipv6.conf.all.forwarding
echo "== writer root"; ls /var/lib/kura-management-nm-writer/nm/ | head -30; cat /var/lib/kura-management-nm-writer/nm/nat-confirmed.json 2>/dev/null | head -c 600; echo
echo "== history"; ls /var/lib/kura-management-nm-writer/nm/history | head -30
echo "== lease/operation"; cat operation.id; ls /srv/yofc-r297 | head -80
