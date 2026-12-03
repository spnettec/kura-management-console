#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
phase=$1
case "$phase" in cold|absent) ;; *) exit 2;; esac
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r205-filesystem-factory []'
rc=0
docker --context orbstack exec -i "$id" bash -s > "$r/evidence/restart-$phase.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
test "$(stat -c %d:%i /)" = 1048610:12953207
test "$(sha256sum /etc/machine-id | cut -d ' ' -f 1)" = 779a54a32bc9c6fc3a4066063a0e3e02341fec74c19df941a261845a87cbab62
systemctl show -p MainPID -p InvocationID kura
systemctl stop kura
test "$(systemctl show --value -p MainPID kura)" = 0
test "$(systemctl is-active kura)" = inactive
printf 'Main confirmed fully stopped\n'
stat -c 'Root %d:%i' /
sha256sum /opt/eclipse/kura/data/r205-factory/store.p12
stat -c 'store %d:%i mode=%a owner=%U:%G' /opt/eclipse/kura/data/r205-factory/store.p12
systemctl start kura
GUEST
printf 'cold-restart-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
cat "$r/evidence/restart-$phase.log"
test "$rc" = 0
bash "$r/control/run-phase.sh" "$phase"
docker --context orbstack exec -i "$id" bash -s < "$r/control/main.sh" > "$r/evidence/main-$phase.log" 2>&1
cat "$r/evidence/main-$phase.log"
