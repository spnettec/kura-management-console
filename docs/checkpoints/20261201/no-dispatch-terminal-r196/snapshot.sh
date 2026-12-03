#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
phase=${1:?snapshot label required}
operation=${2:-}
test "$(docker --context orbstack inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r196-no-dispatch-terminal none []'
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
jq -cn --arg root "$root" --arg operation "$operation" --slurpfile anchor "$e/anchor.json" --slurpfile fixture "$e/full-fixture.json" '{root:$root,operation:$operation,anchor:$anchor[0],fixture:$fixture[0]}' |
    docker --context orbstack exec -i "$id" python3 -B -c "$(cat "$r/control/native.py")" > "$e/$phase-native.json"
printf 'native-%s\t0\n' "$phase" >> "$e/exit-codes.tsv"
