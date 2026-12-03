#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
name=${1:?snapshot label}
id=$(cat "$e/id")
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r197b-generation-preflight none []'
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
ids=$(cut -f2 "$e/preparation-dispatches.tsv" | jq -Rsc 'split("\n")|map(select(length>0))')
cancelled=null
if [[ -s "$e/cancel-original.jsonl" ]]; then cancelled=$(jq -cs 'map(select(has("result")))|first|.result' "$e/cancel-original.jsonl"); fi
jq -cn --arg root "$root" --argjson ids "$ids" --argjson cancelled "$cancelled" '{root:$root,ids:$ids,cancelled:$cancelled}' |
    docker --context orbstack exec -i "$id" python3 -B -c "$(cat "$r/control/check-native.py")" > "$e/$name-native.json"
printf 'native-%s\t0\n' "$name" >> "$e/exit-codes.tsv"
