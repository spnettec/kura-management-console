#!/bin/bash
set -euo pipefail
umask 077
b=.management-restart-20261201/nm-companion-removal-r144b
id=$(cat "$b/evidence/current.id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect --format '{{.Name}} {{.State.Status}} {{.State.OOMKilled}} {{len .Mounts}}' "$id")" = '/yofc-nm-remove-r144b-current exited false 0'
for n in check-held.py stop-boundary.sh pending.py; do "${d[@]}" cp "$b/control/$n" "$id:/srv/$n"; done
"${d[@]}" cp "$b/private/plan" "$id:/srv/r144-fixture"
"${d[@]}" start "$id"
for ((i=0;i<80;i++)); do "${d[@]}" exec "$id" systemctl is-active --quiet NetworkManager kura-management-agent-v2 && break; sleep .5; done
"${d[@]}" exec "$id" sh -ec 'stat -c "Root %d:%i" /; sha256sum /etc/machine-id' > "$b/evidence/cold-identity.log"
for line in "$(grep '^Root ' "$b/evidence/current-install.log")" "$(grep -F '  /etc/machine-id' "$b/evidence/current-install.log")"; do grep -Fx "$line" "$b/evidence/cold-identity.log"; done
run() { local rc=0 name=$1; shift; "${d[@]}" exec "$id" "$@" > "$b/evidence/$name.log" 2>&1 || rc=$?; echo "$rc" > "$b/evidence/$name.exit"; tail -2 "$b/evidence/$name.log" | cut -c1-170; return "$rc"; }
run stop-boundary bash /srv/stop-boundary.sh
run journal-pending python3 -B /srv/pending.py
"${d[@]}" exec "$id" systemctl poweroff --no-block
for ((i=0;i<40;i++)); do test "$("${d[@]}" inspect --format '{{.State.Status}}' "$id")" = exited && break; sleep .5; done
test "$("${d[@]}" inspect --format '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' "$id")" = 'exited 0 false'
