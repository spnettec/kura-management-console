#!/bin/bash
set -euo pipefail
cd /srv/yofc-r292
test "$(stat -c %d:%i /)" = "$(cat root)"
cmp boot.id /proc/sys/kernel/random/boot_id
# On a VM kura.service is enabled: the released gate lets an ordinary Main start at boot before the fixtures relink.
pre=$(systemctl show -P MainPID kura.service)
if test "$pre" = 0; then before=$(wc -l < /var/log/kura.log); else before=0; fi
echo "kura Main before the ordinary check: $pre (boot $(cat /proc/sys/kernel/random/boot_id), started $(systemctl show -P ActiveEnterTimestamp kura.service))"
systemctl start kura.service
main=$(systemctl show -P MainPID kura.service)
test "$main" -gt 1
for attempt in {1..70}; do
    if [[ $(readlink /proc/"$main"/fd/9 || true) == /run/kura-key-service/writers/lease.lock ]] &&
        ss -H -ltnp '( sport = :443 )' | grep -F "pid=$main," > ordinary-listener.log &&
        tail -n +"$((before + 1))" /var/log/kura.log | grep -F 'Applying configuration using NetworkManager Dbus connector' > ordinary-nm.log &&
        test "$pre" = 0 -o "$(systemctl show -P ActiveEnterTimestampMonotonic kura.service)" -gt 0; then
        break
    fi
    sleep 1
done
test -s ordinary-listener.log
test -s ordinary-nm.log
test "$(systemctl show -P MainPID kura.service)" = "$main"
test "$(awk '/^Uid:/{print $2}' /proc/"$main"/status)" = "$(id -u kurad)"
test "$(basename "$(readlink /proc/"$main"/exe)")" = java
test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
test "$(cat /proc/"$main"/cgroup)" = "0::$(systemctl show -P ControlGroup kura.service)"
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/"$main"/status
grep -Eq '^CapEff:[[:space:]]+0000000000000400$' /proc/"$main"/status
test "$(systemctl show -P MainPID NetworkManager.service)" = "$(cat nm.pid)"
test "$(nmcli -g GENERAL.CON-UUID device show y289edit)" = "$(cat edit.uuid)"
nmcli -g IP4.ADDRESS device show y289edit | grep -Fx '203.0.113.3/24'
! nft list table inet yofc_nm
nft list chain ip nat postrouting-kura
status=$(curl -ksS --max-time 5 https://127.0.0.1/ -o /dev/null -w '%{http_code}')
[[ $status == 200 || $status == 302 || $status == 303 ]]
printf 'Ordinary Main %s HTTPS %s\n' "$main" "$status"
cat ordinary-listener.log ordinary-nm.log
systemctl show -p MainPID -p InvocationID -p ActiveState kura.service NetworkManager.service kura-management-agent-v2.service
