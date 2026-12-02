#!/bin/bash
set -euo pipefail
b=.management-restart-20261201/nm-companion-removal-r144b
id=$(cat "$b/evidence/current.id")
d=(docker --context orbstack)
test "$(cat "$b/evidence/journal-pending.exit")" = 0
test "$("${d[@]}" inspect --format '{{.Name}} {{.State.Status}}' "$id")" = '/yofc-nm-remove-r144b-current exited'
"${d[@]}" cp "$b/control/read-cold.py" "$id:/srv/read-cold.py"
"${d[@]}" start "$id"
for ((i=0;i<60;i++)); do "${d[@]}" exec "$id" systemctl is-active --quiet NetworkManager kura-management-agent-v2 && break; sleep .5; done
expected=$(awk '/^operation / {print $2} / ino [0-9]+ sha256 / {print $3;print $5}' "$b/evidence/journal-pending.log")
args=()
while IFS= read -r n; do args+=("$n"); done <<< "$expected"
test "${#args[@]}" = 7
"${d[@]}" exec "$id" python3 -B /srv/read-cold.py "${args[@]}"
"${d[@]}" exec "$id" systemctl poweroff --no-block
for ((i=0;i<40;i++)); do test "$("${d[@]}" inspect --format '{{.State.Status}}' "$id")" = exited && break; sleep .5; done
test "$("${d[@]}" inspect --format '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
