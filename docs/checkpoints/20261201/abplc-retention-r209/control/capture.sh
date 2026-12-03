#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
d=$(cat "$r/evidence/id");phase=$1
[[ "$phase" =~ ^[a-z][a-z0-9-]{1,35}$ ]]
test ! -e "$r/evidence/state-$phase.txt"
docker --context orbstack exec -i "$d" bash -s > "$r/evidence/state-$phase.txt" <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048610:12986741
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = a291954d97dcc420f0c2bc5f8f1903c2d2642788e539e90041fde52df66d7a3b
stat -c 'Root=%d:%i' /
systemctl show -p MainPID -p InvocationID -p ActiveState kura kura-management-agent-v2 r209-cip-peer r209-cip-proxy
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
find /opt/eclipse/kura/packages/ -maxdepth 1 -type f -name 'yofc-iot-apps-abplc*.dp' -exec sha256sum {} +
if test -f /opt/eclipse/kura/packages/dpa.properties; then grep '^yofc-iot-apps-abplc=' /opt/eclipse/kura/packages/dpa.properties || :; fi
find /opt/eclipse/kura/data/configuration-dispatch-journal-v1 -type f ! -name journal.lock -print0 | sort -z | xargs -0 sha256sum
GUEST
printf 'capture-%s\t0\n' "$phase" >> "$r/evidence/exit-codes.tsv"
