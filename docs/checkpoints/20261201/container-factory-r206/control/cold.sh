#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
phase=$1
case "$phase" in cold|absent) ;; *) exit 2;; esac
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r206-container-factory []'
rc=0
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/restart-$phase.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
test "$(stat -c '%d:%i' /)" = 1048610:12956569
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = 60018f75d2a552fa612a04a584281a61cfd22b491382a6f5d8cc21a77fe086af
systemctl show -p MainPID -p InvocationID kura
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test "$(systemctl is-active kura)" = inactive
printf 'Main confirmed fully stopped\n'
stat -c 'Root %d:%i' /
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
test -z "$(docker ps -aq)"
systemctl start kura
GUEST
printf 'cold-restart-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
cat "$r/evidence/restart-$phase.log"
test "$rc" = 0
bash "$r/control/run-phase.sh" "$phase"
bash "$r/control/capture-data.sh" "$phase"
docker --context orbstack exec -i "$id" bash -s < "$r/control/main.sh" > "$r/evidence/main-$phase.log" 2>&1
