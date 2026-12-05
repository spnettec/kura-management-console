set -uo pipefail
cd /srv/yofc-r297
echo "== ip6 filter"; nft list chain ip6 filter forward-kura; nft list chain ip6 filter forward-kura-ipf; nft list chain ip6 filter forward-kura-pf
echo "== ip filter (v4)"; nft list chain ip filter forward-kura; nft list chain ip filter forward-kura-ipf; nft list chain ip filter forward-kura-pf
echo "== ip nat postrouting-kura"; nft list chain ip nat postrouting-kura; nft list chain ip nat postrouting-kura-pf
echo "== roles"; cat /var/lib/kura-management-nm-writer/nm-ownership/$(cat operation.id).lease.json | head -c 1500; echo
ls /var/lib/kura-management-nm-writer/
echo "== confirmed nat"; ls /var/lib/kura-management-nm-writer/nm-* 2>/dev/null | head; find /var/lib/kura-management-nm-writer -maxdepth 2 -name 'nat*' | head
echo "== upstream ns"; ip -n r297-wan -br addr; ip -n r297-wan -6 route; ip -n r297-v6 -br addr; ip -n r297-v6 -6 route | grep -v fe80 | head; ip -n r297-v4 -br addr
echo "== mtu"; ip -br link | awk '{print $1}' | grep y289 | while read i; do echo "$i $(cat /sys/class/net/$i/mtu)"; done; ip -n r297-v6 -d link show vlan235 | grep -o 'mtu [0-9]*'
echo "== kura-dhcp"; systemctl is-active kura-dhcp; journalctl -b -u kura --no-pager | grep -c 'NM_CONFIRMED_MIRROR_UNAVAILABLE'
