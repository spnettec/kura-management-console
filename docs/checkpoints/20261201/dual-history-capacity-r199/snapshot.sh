#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
target=${1:?snapshot phase required}
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r199-dual-history-capacity none []'
root=$(awk '$1=="Root"{print $2}' "$e/scene.log")
old=$(jq -er .id "$e/limit-dispatch.json")
probe=""
if [[ -s "$e/probe-dispatch.json" ]]; then probe=$(jq -er .id "$e/probe-dispatch.json"); fi
jq -cn --arg root "$root" --arg old "$old" --arg probe "$probe" --slurpfile anchor "$e/anchor.json" \
    --slurpfile fixture "$e/gwt-fixture.json" --slurpfile fill "$e/backfill-root.jsonl" \
    '{root:$root,old:$old,probe:$probe,anchor:$anchor[0],fixture:$fixture[0],root_fill:[$fill[]|select(.step=="closed")],root_control:[$fill[]|select(.step=="capacity-control")][0]}' |
    "${d[@]}" exec -i "$id" python3 -B -c "$(cat "$r/control/observe.py")" > "$e/$target-native.json"
printf 'native-%s\t0\n' "$target" >> "$e/exit-codes.tsv"
