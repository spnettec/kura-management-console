#!/bin/sh
set -eu
cd /var/tmp/r68
test ! -e agent-init.id
test "$(hostname)" = yofc-six-rollback-r68-20261202
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-agent)" = installed
umask 077
cat /proc/sys/kernel/random/uuid > agent-init.id
python3 -B /usr/lib/kura-management-agent/runtime_setup.py initialize --request-id "$(cat agent-init.id)"
systemctl start kura-management-agent-v2
systemctl is-active kura-management-agent-v2
p=$(systemctl show -p MainPID --value kura-management-agent-v2)
test "$p" -gt 1
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$p/status"
test "$(awk '/^CapEff:/{print $2}' "/proc/$p/status")" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' "/proc/$p/status")" = 1
test "$(stat -c %u "/proc/$p")" != 0
