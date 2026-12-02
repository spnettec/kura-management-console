#!/bin/bash
set -euo pipefail
b=.management-restart-20261201/nm-companion-disabled-r146
id=$(cat "$b/evidence/current.id"); d=(docker --context orbstack)
test "$("${d[@]}" inspect --format '{{.Name}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{len .Mounts}}' "$id")" = '/yofc-nm-removal-r146 exited 0 false 0'
"${d[@]}" inspect --format '{{.Id}} {{.Image}} {{.GraphDriver.Data.UpperDir}}' "$id" | cmp - "$b/private/original-overlay"
"${d[@]}" start "$id"
for ((i=0;i<60;i++)); do "${d[@]}" exec "$id" sh -c 'systemctl is-active --quiet NetworkManager kura-management-agent-v2 && test -S /run/kura-management-agent-runtime/control.sock' > /dev/null 2>&1 && exit 0; sleep .4; done
exit 1
