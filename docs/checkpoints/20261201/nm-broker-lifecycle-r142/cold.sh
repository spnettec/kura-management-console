#!/bin/bash
set -euo pipefail
b="$PWD/.management-restart-20261201/nm-broker-lifecycle-r142"
id=$(cat "$b/evidence/id")
test "$id" = 3f0184931d3acf3e0b392045a2b137e57140afa74ea3849e138ab9248da8efcf
d=(docker --context orbstack)
state() { "${d[@]}" inspect --format '{{.Name}} {{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{json .Mounts}}' "$id"; }
test "$(state)" = '/yofc-nm-broker-r142-20261203 running 0 false []'
"${d[@]}" exec "$id" systemctl poweroff --no-block
for ((i=0;i<40;i++)); do test "$(state)" = '/yofc-nm-broker-r142-20261203 exited 0 false []' && break; sleep 0.5; done
test "$(state)" = '/yofc-nm-broker-r142-20261203 exited 0 false []'
state
if test "$1" = restart; then
    "${d[@]}" start "$id"
    for ((i=0;i<60;i++)); do "${d[@]}" exec "$id" sh -c 'test -S /run/kura-management-agent-runtime/control.sock && systemctl is-active --quiet NetworkManager' && break; sleep 0.5; done
    "${d[@]}" exec "$id" bash -ec 'test "$(stat -c %d:%i /)" = 191:11723402; cd /srv/r142; dpkg-query -W -f "\${db:Status-Abbrev} \${Version}\n" kura-management-nm-observer; python3 -B probe.py cold-unpacked'
fi
