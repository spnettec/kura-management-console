set -euo pipefail
cd /srv/yofc-r277
test "$(stat -c %d:%i /)" = "$(cat root)"
bash r302-fixture-routes.sh >/dev/null
echo "versions: $(dpkg-query -W -f='${Package}=${Version} ' kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires)"
echo "services: $(systemctl is-active kura NetworkManager kura-management-agent-v2 | paste -sd' ')  nft masquerade=$(nft list ruleset 2>/dev/null | grep -c masquerade) forwarding=$(sysctl -n net.ipv4.ip_forward)/$(sysctl -n net.ipv6.conf.all.forwarding)"
nmcli -t -f NAME,DEVICE,STATE con show | grep y277
p=$((21000+RANDOM%5000)); python3 packets.py check "$1" "$p" "$2" 1 1 2>&1 | tail -7 | cut -c1-210
