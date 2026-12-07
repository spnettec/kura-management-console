# R376 guest: a legal Main when Kura is installed; the agent service when the agent is installed.
set -euo pipefail
subset=$1
has() { [[ "$subset" == *"$1"* ]]; }
has A && systemctl is-active kura-management-agent-v2.service
has C || { echo "no Kura in this subset"; exit 0; }
systemctl is-active kura-key-recovery kura NetworkManager
p=$(systemctl show -p MainPID --value kura)
test "$p" -gt 1
stat -c 'Root %d:%i' /
test "$(cat /proc/"$p"/cgroup)" = "0::$(systemctl show --value -p ControlGroup kura)"
test "$(awk '/^Uid:/{print $2}' /proc/"$p"/status)" = "$(id -u kurad)"
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/"$p"/status
grep -Eq '^CapEff:[[:space:]]+0000000000000400$' /proc/"$p"/status
setpriv --reuid=kurad --regid=kurad --init-groups --bounding-set=-all,+net_bind_service --inh-caps=-all,+net_bind_service --ambient-caps=-all,+net_bind_service --no-new-privs bash -ec '
  test "$(basename "$(readlink /proc/"$1"/exe)")" = java
  lease=$(readlink /proc/"$1"/fd/9)
  test "$lease" = /run/kura-key-service/writers/lease.lock
  printf "Java Main %s lease %s\n" "$1" "$lease"
' sh "$p"
status=$(curl -fsS --cacert /etc/kura/recovery-tls/server.crt https://localhost:9443/ -o /dev/null -w '%{http_code}')
test "$status" = 200
printf 'Recovery HTTPS %s\n' "$status"
test -z "$(dpkg --audit)"
