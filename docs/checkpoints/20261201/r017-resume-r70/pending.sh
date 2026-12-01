#!/bin/sh
set -eu
cd /var/tmp/r70
agent(){ python3 -B /usr/lib/kura-management-console/installer.py "$@" --operation "$(cat grant.id)" --initialization "$(cat init.id)"; }
test ! -d "/var/lib/kura-management-agent-admin/kura-remote-switch/$(cat grant.id)"
test -f /var/lib/kura-management-agent-admin/.kura-remote-switch-pending.json
grep -qx 'AGENT_KURA_REMOTE_MANAGEMENT=0' /etc/kura-management-agent-runtime/agent.env
agent agent-status
sha256sum /var/lib/kura-management-agent-admin/.kura-remote-switch-pending.json > pending.sha256
systemctl start kura-management-enrollment-reader.socket
test "$(systemctl is-active kura-management-enrollment-reader.socket)" = active
rc=0; agent agent-complete > refused.txt 2>&1 || rc=$?
test "$rc" != 0
grep -F 'Host installer action failed' refused.txt
echo "busy-completion-exit=$rc"
sha256sum --quiet -c pending.sha256
test ! -d "/var/lib/kura-management-agent-admin/kura-remote-switch/$(cat grant.id)"
systemctl stop kura-management-enrollment-reader.socket
python3 -B /usr/lib/kura-management-console/installer.py agent-overview
