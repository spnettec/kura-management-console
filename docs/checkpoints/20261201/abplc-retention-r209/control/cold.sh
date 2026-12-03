#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
phase=${1:-absent}
[[ "$phase" == absent || "$phase" == deleted ]]
test ! -e "$r/evidence/main-cold-restart-$phase.log"
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/main-cold-restart-$phase.log" 2>&1 <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048610:12986741
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = a291954d97dcc420f0c2bc5f8f1903c2d2642788e539e90041fde52df66d7a3b
systemctl show -p MainPID -p InvocationID kura r209-cip-peer r209-cip-proxy
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test "$(systemctl is-active kura)" = inactive
printf 'Main confirmed fully stopped\n'
systemctl is-active --quiet r209-cip-peer
systemctl is-active --quiet r209-cip-proxy
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
systemctl start kura
GUEST
for attempt in {1..70}; do
 if docker --context orbstack exec "$id" sh -ec 'ss -H -ltn "( sport = :443 )" | grep -q .'; then break; fi
 sleep .5
done
docker --context orbstack exec -i "$id" bash -s < "$r/control/main.sh" > "$r/evidence/main-cold-$phase.log" 2>&1
printf 'same-root-main-cold-%s\t0\n' "$phase" >> "$r/evidence/exit-codes.tsv"
