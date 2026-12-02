#!/bin/bash
set -euo pipefail
cd /srv/yofc-r155
test "$(hostname)" = yofc-six-component-release-r155-20261203
test "$(cat root)" = "$(stat -c '%d:%i' /)"
sha256sum --strict -c machine.sha256
p=/usr/lib/kura-management-agent/runtime_setup.py
systemctl stop kura.service kura-management-agent-v2.service
for cmd in initialize authorize-kura-peer authorize-enrollment-reader; do
    request=$(cat /proc/sys/kernel/random/uuid)
    python3 -B "$p" "$cmd" --request-id "$request" > "$cmd.result"
    echo "$cmd completed: $request"
    if [ "$cmd" = initialize ]; then systemctl stop kura.service kura-management-agent-v2.service; fi
done
systemctl enable --now kura-management-agent-v2.service
systemctl start kura.service
