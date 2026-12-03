#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
phase=$1
case "$phase" in cold|absent) ;; *) exit 2;; esac
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r207-container-startup []'
test ! -e "$r/evidence/restart-$phase.log"
rc=0
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/restart-$phase.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048696:12970533
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = 33ccbf078385e7489ecaede8366cbc1e2dbb55799395c60f6b90b680953a9959
systemctl show -p MainPID -p InvocationID kura
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test "$(systemctl is-active kura)" = inactive
printf 'Main confirmed fully stopped\n'
test -z "$(docker ps -aq)"
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
systemctl start kura
GUEST
printf 'cold-restart-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
test "$rc" = 0
for attempt in {1..70}; do
 if docker --context orbstack exec "$id" sh -ec 'ss -H -ltn "( sport = :443 )" | grep -q .'; then break; fi
 sleep .5
done
# Business is read before either browser access or any observation trigger.
python3.12 "$r/control/business-read.py" "$phase"
bash "$r/control/observe.sh" "$phase"
bash "$r/control/capture-data.sh" "$phase"
docker --context orbstack exec -i "$id" bash -s < "$r/control/main.sh" > "$r/evidence/main-$phase.log" 2>&1
