set -uo pipefail
cd /srv/yofc-r321b
new=$(cat /proc/sys/kernel/random/boot_id); echo "boot before $(cat boot-owned.id) now $new"; test "$new" != "$(cat boot-owned.id)" && echo new-boot
test "$(stat -c %d:%i /)" = "$(cat root)" && echo same-root
systemctl show kura-management-nm-firewall-boot.service kura-management-nm-core-boot.socket NetworkManager.service kura-management-agent-v2.service kura.service -p Id -p ActiveState -p SubState -p Result -p MainPID -p ExecMainStatus | paste -sd' ' | sed 's/Id=/\nId=/g'
journalctl -b --no-pager -u kura-management-nm-firewall-boot.service -u 'kura-management-nm-core-boot@*.service' -u kura.service -u firewall.service | grep -vE "Started|Starting|Deactivated successfully" | tail -14 | cut -c1-260
echo "refused=$(journalctl -b --no-pager | grep -c 'startup refused' || true) handover-refused=$(journalctl -b --no-pager | grep -c 'handover request refused' || true)"
nft list tables | head; iptables -S | grep -c -- -kura; iptables -t nat -S | grep -c MASQUERADE; cat /proc/sys/net/ipv4/ip_forward
ls /var/lib/kura-management-nm-writer/firewall/ /var/lib/kura-management-nm-writer/firewall/boot-restore 2>&1 | head
nmcli -t -f NAME,DEVICE,STATE con show | grep y289
cat /proc/sys/net/ipv6/conf/all/forwarding; stat -c '%a %U:%G %n' /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf; sha256sum /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf
