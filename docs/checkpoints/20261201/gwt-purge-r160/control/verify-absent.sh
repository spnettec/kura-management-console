set -euo pipefail
cd /srv/yofc-r160
test "$(stat -c '%d:%i' /)" = "$(cat root)"
sha256sum --status -c machine.sha256
systemctl is-active kura-key-recovery kura kura-management-agent-v2 NetworkManager
pid=$(systemctl show --value -p MainPID kura.service)
test "$pid" -gt 1
test "$(cat "/proc/$pid/cgroup")" = "0::$(systemctl show --value -p ControlGroup kura.service)"
test "$(awk '/^Uid:/{print $2}' /proc/$pid/status)" = "$(id -u kurad)"
setpriv --reuid=kurad --regid=kurad --init-groups --bounding-set=-all,+net_bind_service --inh-caps=-all,+net_bind_service --ambient-caps=-all,+net_bind_service --no-new-privs bash -ec '
p=$1
readlink "/proc/$p/exe"; test "$(basename "$(readlink "/proc/$p/exe")")" = java
lease=$(readlink "/proc/$p/fd/9")
test "$lease" = /run/kura-key-service/writers/lease.lock
printf "MainPID=%s lease=%s\n" "$p" "$lease"
ss -H -lntp "( sport = :443 )"
for f in /proc/"$p"/fd/*; do readlink "$f" || :; done | grep -F /plugins/4s/org.eclipse.kura.script.provider- | sort -u
' sh "$pid"
status=$(curl -fsS --cacert /etc/kura/recovery-tls/server.crt https://localhost:9443/ -o /dev/null -w '%{http_code}')
test "$status" = 200
printf 'Recovery HTTPS %s\n' "$status"
a=$(systemctl show -p MainPID --value kura-management-agent-v2)
awk '/^(Uid|CapEff|NoNewPrivs):/{print}' /proc/"$a"/status
test "$(awk '/CapEff/{print $2}' /proc/"$a"/status)" = 0000000000000000

test ! -e /opt/eclipse/kura/siblings/management-ui/6s/org.eclipse.kura.web2_3.0.0-SNAPSHOT.jar
rc=0
status=$(curl -ksS --connect-timeout 4 -o /run/r160-absent-body -w '%{http_code}' https://127.0.0.1/admin/auth) || rc=$?
echo "GET /admin/auth curl_rc=$rc http=$status"
case "$rc:$status" in
   0:404|0:410) sha256sum /run/r160-absent-body;;
   7:000) test -z "$(ss -H -ltn '( sport = :443 )')";;
   *) exit 4;;
esac
