#!/bin/sh
set -eu
cd /var/tmp/r70
test "$(hostname)" = yofc-r017-resume-r70-20261202
test ! -e init.id
umask 077
test -z "$(dpkg --audit)"
dpkg --verify kura-management-console-installer
systemctl stop kura kura-management-agent-v2 kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
for op in init peer reader grant; do cat /proc/sys/kernel/random/uuid > "$op.id"; done
setup=/usr/lib/kura-management-agent/runtime_setup.py
python3 -B "$setup" initialize --request-id "$(cat init.id)"
python3 -B "$setup" authorize-kura-peer --request-id "$(cat peer.id)"
python3 -B "$setup" authorize-enrollment-reader --request-id "$(cat reader.id)"
sha256sum /var/lib/kura-management-agent-admin/initialization.json /etc/kura-management-runtime/agent.json /etc/kura-management-runtime/continuity.json /var/lib/kura-management-agent-runtime/results.sqlite.plan-key > unchanged.sha256
python3 -B /usr/lib/kura-management-console/installer.py agent-overview
