set -euo pipefail
# Used instead of main-unconfigured.sh while kura-deployment is not configured: Main must not start at all.
cd /srv/yofc-r364
test "$(systemctl show -p MainPID --value kura)" = 0
test "$(systemctl show -p ControlPID --value kura)" = 0
test "$(systemctl show -p NRestarts --value kura)" = 0
test "$(systemctl show -p ActiveState --value kura)" = inactive
test "$(systemctl show -p UnitFileState --value kura)" = enabled
test -e /run/systemd/generator.early/kura.service.d/90-kura-deployment-maintenance.conf
echo 'kura.service enabled, inactive, MainPID 0, ControlPID 0, NRestarts 0; Main gate assertion present'
stat -c 'Root %d:%i' /
sha256sum /etc/machine-id
systemctl is-active kura-key-recovery kura-management-agent-v2 NetworkManager
status=$(curl -fsS --cacert /etc/kura/recovery-tls/server.crt https://localhost:9443/ -o /dev/null -w '%{http_code}')
test "$status" = 200
printf 'Recovery HTTPS %s\n' "$status"
sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml
