#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
d=(docker --context orbstack)
id=$(cat "$e/id")
test "$(jq -r .pass "$e/browser-limit-read.json")" = true
bash "$r/control/snapshot.sh" full
jq -e '.active==64 and (.receipts|length)==64 and (.senderIds|length)==0 and (.operations|length)==0' "$e/full-native.json" >/dev/null
bash "$r/control/run-browser.sh" archive
bash "$r/control/snapshot.sh" archived
jq -e '.active==63 and (.receipts|length)==64 and (.senderIds|length)==1 and (.operations|length)==0' "$e/archived-native.json" >/dev/null
bash "$r/control/run-browser.sh" readmit
bash "$r/control/snapshot.sh" readmitted
jq -e '.active==64 and (.receipts|length)==65 and (.senderIds|length)==1 and (.operations|length)==0' "$e/readmitted-native.json" >/dev/null
"${d[@]}" exec "$id" systemctl restart kura.service
printf 'restart-kura-main\t0\n' >> "$e/exit-codes.tsv"
bash "$(dirname "$r")/asset-clone-r187/control/wait-auth.sh" "$id" > "$e/after-restart-auth.txt"
bash "$r/control/run-browser.sh" cold
bash "$r/control/snapshot.sh" cold
jq -en --slurpfile warm "$e/readmitted-native.json" --slurpfile cold "$e/cold-native.json" \
    '($warm[0].main!=$cold[0].main) and (($warm[0]|del(.main))==($cold[0]|del(.main)))'
printf 'cold-native-continuity\t0\n' >> "$e/exit-codes.tsv"
