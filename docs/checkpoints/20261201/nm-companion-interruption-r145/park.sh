#!/bin/bash
set -euo pipefail
b=.management-restart-20261201/nm-companion-interruption-r145
id=$(cat "$b/evidence/current.id")
d=(docker --context orbstack)
state() { "${d[@]}" inspect --format '{{.Name}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{len .Mounts}}' "$id"; }
test "$(state)" = '/yofc-nm-removal-r145 running 0 false 0'
"${d[@]}" exec "$id" systemctl poweroff --no-block
for ((i=0;i<80;i++)); do test "$(state)" = '/yofc-nm-removal-r145 exited 0 false 0' && break; sleep .25; done
test "$(state)" = '/yofc-nm-removal-r145 exited 0 false 0'
state
