#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
for name in cip-proxy.py peer-client.py; do
 docker --context orbstack cp "$r/control/$name" "$id:/srv/yofc-r209/$name"
done
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/start-peer.log" 2>&1 <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048610:12986741
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = a291954d97dcc420f0c2bc5f8f1903c2d2642788e539e90041fde52df66d7a3b
test -z "$(ss -H -ltn '( sport = :44818 or sport = :44819 )')"
install -m 644 /srv/yofc-r209/cip-proxy.py /usr/local/lib/yofc-r209-peer/cip-proxy.py
systemd-run --unit=r209-cip-peer --property=User=nobody --property=Group=nogroup \
 --property=StateDirectory=yofc-r209-peer --property=NoNewPrivileges=yes \
 --setenv=PYTHONPATH=/usr/local/lib/yofc-r209-peer \
 /usr/bin/python3 -m cpppo.server.enip.historize /var/lib/yofc-r209-peer/tag-history.hst \
 --address 127.0.0.1:44818 -v --print Original=DINT Counter=DINT Ratio=REAL Enabled=BOOL
systemd-run --unit=r209-cip-proxy --property=User=nobody --property=Group=nogroup \
 --property=StateDirectory=yofc-r209-proxy --property=NoNewPrivileges=yes \
 /usr/bin/python3 /usr/local/lib/yofc-r209-peer/cip-proxy.py
for attempt in {1..30}; do
 if test "$(ss -H -ltn '( sport = :44818 or sport = :44819 )' | wc -l)" = 2; then break; fi
 sleep .5
done
systemctl is-active --quiet r209-cip-peer
systemctl is-active --quiet r209-cip-proxy
ss -H -ltnp '( sport = :44818 or sport = :44819 )'
systemctl show -p MainPID -p InvocationID -p User -p Group r209-cip-peer r209-cip-proxy
PYTHONPATH=/usr/local/lib/yofc-r209-peer python3 /srv/yofc-r209/peer-client.py seed
GUEST
