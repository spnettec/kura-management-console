#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r207-container-startup []'
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/services-stopped.log" 2>&1 <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048696:12970533
systemctl stop kura kura-management-agent-v2 kura-key-recovery r207-packages
for unit in kura kura-management-agent-v2 kura-key-recovery r207-packages; do
 printf 'unit=%s\n' "$unit"
 systemctl show -p MainPID -p ActiveState -p SubState "$unit"
 test "$(systemctl show --value -p MainPID "$unit")" = 0
 test "$(systemctl is-active "$unit")" = inactive
done
test -z "$(docker ps -aq)"
GUEST
bash "$r/control/capture-data.sh" park
printf 'normal-product-services-stop\t0\n' >> "$r/evidence/exit-codes.tsv"
