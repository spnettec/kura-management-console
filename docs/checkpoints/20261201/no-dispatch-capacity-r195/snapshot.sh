#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
phase=${1:?snapshot label required}
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r195-no-dispatch-capacity none []'
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
unrecorded=$(awk -F '\t' '$1==65{print $2}' "$e/dispatches.tsv")
jq -cn --arg root "$root" --arg unrecorded "$unrecorded" --slurpfile anchor "$e/anchor.json" '{root:$root,anchor:$anchor[0],unrecorded:$unrecorded}' |
    docker --context orbstack exec -i "$id" python3 -B -c "$(cat "$r/control/native.py")" > "$e/$phase-native.json"
printf 'native-%s\t0\n' "$phase" >> "$e/exit-codes.tsv"
