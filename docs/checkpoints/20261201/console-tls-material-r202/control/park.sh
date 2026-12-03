#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
dc(){ docker --context orbstack "$@"; }
cid=$(cat "$e/center-id")
pg=$(cat "$e/pg-id")
for id in "$cid" "$pg"; do
    test "$(dc inspect -f '{{.Id}} {{index .Config.Labels "org.yofc.kura.fixture"}}' "$id")" = "$id r202-tls-material"
done
for unit in relay grpc-relay; do
    pid=$(cat "$e/$unit-pid")
    command=$(ps -o command= -p "$pid")
    case "$command" in
        "node $r/control/$unit.mjs"|"node .management-restart-20261201/console-tls-material-r202/control/$unit.mjs") ;;
        *) exit 40 ;;
    esac
    kill -TERM "$pid"
done
for unit in relay grpc-relay; do
    pid=$(cat "$e/$unit-pid")
    for attempt in {1..10}; do if ! kill -0 "$pid" 2>/dev/null; then break; fi; sleep 1; done
    ! kill -0 "$pid" 2>/dev/null
done
test "$(dc inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.Pid}}' "$cid")" = 'exited 0 0'
dc stop -t 30 "$pg" >/dev/null
dc inspect -f '{{.Id}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$cid" "$pg" > "$e/parked.tsv"
test "$(awk '$2=="exited" && $3==0 && $4=="false"{n++} END{print n+0}' "$e/parked.tsv")" = 2
dc inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.Pid}}' 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead > "$e/protected-after.txt"
dc exec 55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead stat -c 'root=%d:%i' / >> "$e/protected-after.txt"
orbctl run -m 01M8RG4NQQ4MX3X2VCGE9BRFWF sh -c 'stat -c "root=%d:%i" /; cat /proc/sys/kernel/random/boot_id' >> "$e/protected-after.txt"
cmp "$e/protected-before.txt" "$e/protected-after.txt"
dc ps -q | sort > "$e/after-docker-running.txt"
orbctl list -f json | jq -r '.[]|select(.state=="running")|[.id,.name]|@tsv' > "$e/after-orb-running.tsv"
prlctl list -o uuid --no-header > "$e/after-parallels-running.txt"
for item in docker-running.txt orb-running.tsv parallels-running.txt; do
    cmp "$e/before-$item" "$e/after-$item"
done
printf 'r202-containers-parked-and-r21-r190-unchanged\t0\n' >> "$e/exit-codes.tsv"
