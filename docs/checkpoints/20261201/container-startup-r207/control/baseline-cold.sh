#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/baseline-restart.log" 2>&1 <<'GUEST'
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048696:12970533
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = 33ccbf078385e7489ecaede8366cbc1e2dbb55799395c60f6b90b680953a9959
systemctl show -p MainPID -p InvocationID kura
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test -z "$(docker ps -aq)"
printf 'Main confirmed fully stopped\n'
systemctl start kura
GUEST
for attempt in {1..65}; do
    if docker --context orbstack exec "$id" sh -ec 'ss -H -ltn "( sport = :443 )" | grep -q .'; then break; fi
    sleep .5
done
bash "$r/control/observe.sh" baseline-cold
docker --context orbstack exec "$id" docker ps -a --no-trunc --format '{{.ID}} {{.Names}} {{.State}}' > "$r/evidence/baseline-cold-containers.tsv"
business_rc=0
docker --context orbstack exec "$id" curl --silent --show-error --max-time 3 http://127.0.0.1:18087/ > "$r/evidence/baseline-cold-http.log" 2>&1 || business_rc=$?
printf 'baseline-cold-business-http\t%s\n' "$business_rc" >> "$r/evidence/exit-codes.tsv"
test "$business_rc" = 7
docker --context orbstack exec -i "$id" bash -s < "$r/control/main.sh" > "$r/evidence/main-baseline-cold.log" 2>&1
