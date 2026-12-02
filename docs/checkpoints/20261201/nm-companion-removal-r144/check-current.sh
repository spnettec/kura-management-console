#!/bin/bash
set -euo pipefail
b=.management-restart-20261201/nm-companion-removal-r144b
run() {
  local rc=0 name=$1
  shift
  "$@" > "$b/evidence/$name.log" 2>&1 || rc=$?
  echo "$rc" > "$b/evidence/$name.exit"
  tail -2 "$b/evidence/$name.log" | cut -c1-165
  return "$rc"
}
run current-install bash "$b/control/scene.sh" current
id=$(cat "$b/evidence/current.id")
docker --context orbstack cp "$b/control/acceptance.py" "$id:/srv/acceptance.py"
docker --context orbstack cp "$b/control/fences-clean.sh" "$id:/srv/fences-clean.sh"
run current-writer docker --context orbstack exec "$id" python3 -B /srv/acceptance.py current writer
run current-runtime docker --context orbstack exec "$id" python3 -B /srv/acceptance.py current runtime
run fences-clean docker --context orbstack exec "$id" bash /srv/fences-clean.sh
docker --context orbstack exec "$id" systemctl poweroff --no-block
for ((i=0;i<40;i++)); do test "$(docker --context orbstack inspect --format '{{.State.Status}}' "$id")" = exited && break; sleep .5; done
test "$(docker --context orbstack inspect --format '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
run linux-test-build-stage bash "$b/control/build-linux-tests.sh"
