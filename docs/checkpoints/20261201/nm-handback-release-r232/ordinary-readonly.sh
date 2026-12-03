#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r229/r232
base=..
test "$(stat -c %d:%i /)" = "$(cat "$base/root")"
cmp "$base/boot.id" /proc/sys/kernel/random/boot_id
test "$(systemctl show -P InvocationID kura.service)" = b8e887944c8f4db4906eb29d7366e8e4
test "$(systemctl show -P NRestarts kura.service)" = 0
test "$(systemctl show -P MainPID kura.service)" = 43585
published=/opt/eclipse/kura/user/snapshots/snapshot_1796320286122.xml
systemctl is-active kura.service kura-management-agent-v2.service NetworkManager.service named.service kura-dhcp.service
main=$(systemctl show -P MainPID kura.service)
test "$main" -gt 1
test "$(cat /proc/"$main"/cgroup)" = "0::$(systemctl show -P ControlGroup kura.service)"
test "$(awk '/^Uid:/{print $2}' /proc/"$main"/status)" = "$(id -u kurad)"
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/"$main"/status
grep -Eq '^CapEff:[[:space:]]+0000000000000400$' /proc/"$main"/status
setpriv --reuid=kurad --regid=kurad --init-groups --bounding-set=-all,+net_bind_service     --inh-caps=-all,+net_bind_service --ambient-caps=-all,+net_bind_service --no-new-privs bash -ec '
    test "$(basename "$(readlink /proc/"$1"/exe)")" = java
    test "$(readlink /proc/"$1"/fd/9)" = /run/kura-key-service/writers/lease.lock
    printf "Java Main %s holds the Core writer lease\n" "$1"
' sh "$main"
for attempt in $(seq 1 40); do
    if ss -H -ltnp '( sport = :443 )' | grep -F "pid=$main," > main-https-readonly.txt &&
        tail -n +1878 /var/log/kura.log | grep -F 'Applying configuration using NetworkManager Dbus connector' > nm-provider-readonly.txt; then
        break
    fi
    sleep 1
done
test -s main-https-readonly.txt
test -s nm-provider-readonly.txt
cat main-https-readonly.txt nm-provider-readonly.txt
http=$(curl -ksS --max-time 5 https://localhost/ -o /dev/null -w '%{http_code}')
[[ $http == 200 || $http == 302 || $http == 303 ]]
printf 'Main HTTPS responded %s\n' "$http"

test "$(nmcli -g GENERAL.CON-UUID device show y229edit)" = f50f892a-78c7-477f-bdcd-9f54e0dae7c4
test "$(systemctl show -P MainPID NetworkManager.service)" = 3695
agent_pid=$(systemctl show -P MainPID kura-management-agent-v2.service)
test "$(awk '/^Uid:/{print $2}' /proc/"$agent_pid"/status)" -gt 0
grep -Eq '^CapEff:[[:space:]]+0000000000000000$' /proc/"$agent_pid"/status
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/"$agent_pid"/status
nmcli -g GENERAL.CON-UUID,IP4.ADDRESS device show y229edit | tee network-edit.txt
grep -Fx 203.0.113.3/24 network-edit.txt
awk '/^(Uid|CapEff|NoNewPrivs):/{print}' /proc/"$main"/status /proc/"$agent_pid"/status
echo "2c303f45c5ff09e4f063ccdb3e72314f66d89b803a69b40f23854dca3a402468  $published" | sha256sum -c
test "$(stat -c %i "$published")" = 13094463
test ! -e /var/lib/kura-recovery-launch/selection.json
! nft list table inet yofc_nm
nft list chain ip nat postrouting-kura
systemctl show -p MainPID -p InvocationID -p Result kura.service kura-management-agent-v2.service NetworkManager.service named.service kura-dhcp.service
