#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
label=${1:?label needed}
d=(docker --context orbstack)
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r198-generation-history none []'
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
refused=$(awk -F '\t' '$1==65{print $2}' "$e/preparation-dispatches.tsv")
jq -cn --arg root "$root" --arg refused "$refused" --slurpfile cancellations "$e/cancellations.jsonl" \
    '{root:$root,refused:$refused,cancellations:$cancellations}' | \
    "${d[@]}" exec -i "$id" python3 -B -c "$(cat "$r/control/snapshot-native.py")" > "$e/$label-native.json"
printf 'native-%s\t0\n' "$label" >> "$e/exit-codes.tsv"
