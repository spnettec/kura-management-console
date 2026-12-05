set -uo pipefail
cd /srv/yofc-r277
echo "boot $(cat /proc/sys/kernel/random/boot_id)"; stat -c 'Root %d:%i' /; cat root | sed 's/^/pinned /'
echo "kura links present: $(ip -br link | grep -c y277 || true)"
systemctl show kura.service kura-management-agent-v2.service NetworkManager.service firewall.service -p Id -p ActiveState -p Result -p MainPID | paste -sd' ' | sed 's/Id=/\nId=/g'
journalctl -b --no-pager -u firewall.service -u kura.service | grep -vE "PIDFile|Started|Starting|Deactivated" | tail -6 | cut -c1-200
echo "ownership refusals this boot: $(journalctl -b --no-pager | grep -c -i 'ownership rejected\|startup refused' || true)"
echo "kura chains: $(nft list ruleset 2>/dev/null | grep -c 'jump .*-kura') masquerade=$(nft list ruleset 2>/dev/null | grep -c masquerade) forwarding=$(sysctl -n net.ipv4.ip_forward)/$(sysctl -n net.ipv6.conf.all.forwarding)"
journalctl -b --no-pager -u kura.service | grep -i -m3 -E 'launcher|baseline|restored' | cut -c1-200
