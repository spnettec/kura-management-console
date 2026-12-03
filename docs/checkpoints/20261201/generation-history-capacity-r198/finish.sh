#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$(jq -r .pass "$e/browser-fill.json")" = true
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r198-generation-history none []'
bash "$r/control/snapshot.sh" full
jq -e '.gwtActive==64 and .physicalPrepared==64 and .rootPhysicalOperations==128 and .rootActiveOperations==128 and .refused==null' "$e/full-native.json" >/dev/null
bash "$r/control/run-browser.sh" limit
bash "$r/control/snapshot.sh" limit
jq -e '.gwtActive==64 and .physicalPrepared==64 and .refused.state=="RESERVED" and (.refused.hasNativeRecord|not)' "$e/limit-native.json" >/dev/null
bash "$r/control/run-browser.sh" close
bash "$r/control/snapshot.sh" closed
jq -e '.gwtActive==64 and .refused.state=="NOT_ADMITTED" and .refused.denial and (.refused.hasNativeRecord|not)' "$e/closed-native.json" >/dev/null
bash "$r/control/run-browser.sh" archive
bash "$r/control/snapshot.sh" archived
jq -e '.gwtActive==63 and .rootActiveOperations==127 and .physicalPrepared==64' "$e/archived-native.json" >/dev/null
bash "$r/control/run-browser.sh" readmit
bash "$r/control/snapshot.sh" readmitted
jq -e '.gwtActive==64 and .rootActiveOperations==129 and .rootPhysicalOperations==130 and .physicalPrepared==65' "$e/readmitted-native.json" >/dev/null
"${d[@]}" exec "$id" systemctl restart kura.service
printf 'restart-same-root-main\t0\n' >> "$e/exit-codes.tsv"
bash "$(dirname "$r")/asset-clone-r187/control/wait-auth.sh" "$id" > "$e/after-restart-auth.txt"
bash "$r/control/run-browser.sh" cold
bash "$r/control/snapshot.sh" cold
jq -en --slurpfile warm "$e/readmitted-native.json" --slurpfile cold "$e/cold-native.json" '
  ($warm[0].main!=$cold[0].main) and (($warm[0]|del(.main))==($cold[0]|del(.main)))'
printf 'all-original-native-cold-continuity\t0\n' >> "$e/exit-codes.tsv"
