#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}} {{.State.Status}}' "$id")" = 'r210-wires-direct-purge [] exited'
"${d[@]}" start "$id"
for attempt in {1..45}; do
    if "${d[@]}" exec "$id" systemctl is-active --quiet dbus && \
       "${d[@]}" exec "$id" systemctl is-active --quiet kura-management-agent-v2; then break; fi
    sleep 1
done
"${d[@]}" exec "$id" systemctl is-active dbus kura-management-agent-v2
