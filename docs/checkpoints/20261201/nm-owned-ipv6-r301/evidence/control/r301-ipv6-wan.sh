set -euo pipefail
umask 077
cd /srv/yofc-r297
test "$(hostname)" = yofc-nm-owned-r297-20261205
test "$(stat -c '%d:%i' /)" = "$(cat root)"
ip -n r297-wan addr add 2001:db8:237::2/64 dev upstream 2>/dev/null || ip -n r297-wan addr show dev upstream | grep -F '2001:db8:237::2/64'
systemctl is-active kura NetworkManager kura-management-agent-v2
python3 r301-ipv6-wan.py
