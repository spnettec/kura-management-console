set -euo pipefail
cd /srv/yofc-r277
test "$(stat -c %d:%i /)" = "$(cat root)"
# Fixture destination routes live in the kernel only (Kura rolls external NM profile edits back, R277).
ip route replace 203.0.113.77/32 via 198.51.100.2 dev y277wan1
ip -6 route replace 2001:db8:275:ff::77/128 via 2001:db8:275:2::2 dev y277wan1 metric 100
ip route get 203.0.113.77 from 192.0.2.10 iif y277lan | head -1
ip -6 route get 2001:db8:275:ff::77 from 2001:db8:275:1::10 iif y277lan | grep -o 'dev y277wan1'
