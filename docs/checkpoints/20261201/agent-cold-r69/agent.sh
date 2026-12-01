#!/bin/sh
set -eu
cd /var/tmp/r69
test "$(hostname)" = yofc-agent-cold-r69-20261202
setup=/usr/lib/kura-management-agent/runtime_setup.py
case "$1" in
init)
  test ! -e init.id
  umask 077
  systemctl stop kura kura-management-agent-v2
  for op in init peer reader switch; do cat /proc/sys/kernel/random/uuid > "$op.id"; done
  python3 -B "$setup" initialize --request-id "$(cat init.id)"
  python3 -B "$setup" authorize-kura-peer --request-id "$(cat peer.id)"
  python3 -B "$setup" authorize-enrollment-reader --request-id "$(cat reader.id)"
  python3 -B "$setup" authorize-kura-remote-switch --request-id "$(cat switch.id)" --initialization-id "$(cat init.id)"
  systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2
  ;;
capture|check)
  for i in $(seq 1 30); do test -S /run/kura-management-agent-runtime/control.sock && break; sleep 1; done
  test -S /run/kura-management-agent-runtime/control.sock
  systemctl is-enabled kura-management-agent-v2
  systemctl is-active kura-management-agent-v2
  p=$(systemctl show -p MainPID --value kura-management-agent-v2)
  test "$(readlink /proc/$p/exe)" = /usr/bin/yofc-management-agent
  test "$(stat -c %u /proc/$p)" = "$(id -u kura-management-agent)"
  test "$(awk '/^CapEff:/{print $2}' /proc/$p/status)" = 0000000000000000
  test "$(awk '/^NoNewPrivs:/{print $2}' /proc/$p/status)" = 1
  if test "$1" = capture; then
    test ! -e agent-files.sha256
    sha256sum /etc/kura-management-runtime/agent.json /etc/kura-management-runtime/continuity.json /etc/kura-management-agent-runtime/agent.env /var/lib/kura-management-agent-admin/initialization.json /var/lib/kura-management-agent-runtime/.native-profile-v1 /var/lib/kura-management-agent-runtime/results.sqlite.plan-key > agent-files.sha256
    stat -c '%d:%i' /var/lib/kura-management-agent-runtime/results.sqlite > db.identity
  fi
  sha256sum --quiet --strict -c agent-files.sha256
  test "$(stat -c '%d:%i' /var/lib/kura-management-agent-runtime/results.sqlite)" = "$(cat db.identity)"
  cat /proc/sys/kernel/random/boot_id
  echo "identity, init receipt, settings, continuity, plan key and database inode verified; uid=$(stat -c %u /proc/$p)"
  ;;
*) exit 2;;
esac
