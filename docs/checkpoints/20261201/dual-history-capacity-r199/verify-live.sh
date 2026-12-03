#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r199-dual-history-capacity none []'
test "$(jq -r .pass "$e/browser-seed.json")" = true
root=$(jq -er .root "$e/saturated-native.json")
test "$( "${d[@]}" exec "$id" stat -c '%d:%i' /)" = "$root"
jq -e '(.gwtActiveNoDispatch==64) and (.rootActive==256) and (.rootPhysical==256) and (.nativeOperations==0) and (.old.state=="ORIGINAL_ROOT_RESERVATION_ABSENT")' "$e/saturated-native.json" >/dev/null
first=$(jq -r 'select(.step=="closed" and .number==1).admissionId' "$e/backfill-root.jsonl")
test ! -e "$e/root-archive.jsonl"
rc=0
"${d[@]}" exec -i "$id" python3 -B - archive "$root" "$first" < "$r/control/root-history.py" > "$e/root-archive.jsonl" 2> "$e/root-archive.stderr" || rc=$?
printf 'archive-one-root-attempt\t%s\n' "$rc" >> "$e/exit-codes.tsv"
test "$rc" = 0
bash "$r/control/snapshot.sh" archived
jq -e '(.gwtActiveNoDispatch==64) and (.rootActive==255) and (.rootPhysical==256) and (.nativeOperations==0) and (.old.state=="ORIGINAL_ROOT_RESERVATION_ABSENT")' "$e/archived-native.json" >/dev/null
bash "$r/control/run-browser.sh" read-original
bash "$r/control/run-browser.sh" probe
bash "$r/control/snapshot.sh" probe
jq -e '(.gwtActiveNoDispatch==64) and (.rootActive==256) and (.rootPhysical==257) and (.nativeOperations==0) and (.old.state=="ORIGINAL_ROOT_RESERVATION_ABSENT") and (.probe.state=="NOT_ADMITTED")' "$e/probe-native.json" >/dev/null
rc=0
"${d[@]}" exec "$id" systemctl restart kura.service > "$e/same-root-restart.log" 2>&1 || rc=$?
printf 'same-root-restart-main\t%s\n' "$rc" >> "$e/exit-codes.tsv"
test "$rc" = 0
rc=0
bash "$(dirname "$r")/asset-clone-r187/control/wait-auth.sh" "$id" > "$e/after-restart-auth.txt" 2>&1 || rc=$?
printf 'same-root-ready-after-restart\t%s\n' "$rc" >> "$e/exit-codes.tsv"
test "$rc" = 0
bash "$r/control/run-browser.sh" cold
bash "$r/control/snapshot.sh" cold
jq -en --slurpfile warm "$e/probe-native.json" --slurpfile cold "$e/cold-native.json" '
  ($warm[0].main!=$cold[0].main) and (($warm[0]|del(.main))==($cold[0]|del(.main)))'
printf 'dual-capacity-original-cold-continuity\t0\n' >> "$e/exit-codes.tsv"
