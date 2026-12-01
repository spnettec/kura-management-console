#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/native-id")
orbctl list -r -f json | jq -e --arg id "$id" 'any(.[];.id==$id and .name=="yofc-agent-cold-r69-20261202")' >/dev/null
guest(){ orbctl run -m "$id" -u root "$@"; }
channel(){ guest python3 - "$1" < "$r/control/read-channel.py"; }
guest test -f /opt/eclipse/kura/data/r69-settled/restore.passed
get_agent_pid(){ guest systemctl show -p MainPID --value kura-management-agent-v2; }
original=$(get_agent_pid)
test "$original" -gt 1
channel connected
guest systemctl stop kura
test "$(guest systemctl show -p MainPID --value kura)" = 0
channel disconnected
guest systemctl start kura
channel connected
test "$(get_agent_pid)" = "$original"
guest sh -ec 'cd /var/tmp/r69; sha256sum --quiet --strict -c continuity.sha256; sha256sum --quiet --strict -c agent-files.sha256'
echo "Agent PID $original retained through Core stop and restart; original data verified"
