#!/bin/bash
set -euo pipefail
cd /srv/yofc-r229/r233
test "$(stat -c %d:%i /)" = "$(cat ../root)"
cmp ../boot.id /proc/sys/kernel/random/boot_id
test "$(systemctl show -P MainPID kura.service)" = 0
gate=$(setpriv --regid=kura-management --clear-groups --bounding-set=-all --inh-caps=-all --ambient-caps=-all     --no-new-privs /usr/bin/yofc-management-agent native-nm-firewall-boot check-core)
python3 -B -c 'import json,sys; assert json.loads(sys.argv[1])["state"]=="HANDBACK_RELEASED"' "$gate"
printf '%s\n' "$gate"
systemctl start kura.service
for n in $(seq 1 35); do
    main=$(systemctl show -P MainPID kura.service)
    if test "$main" -gt 1 && [[ $(readlink "/proc/$main/fd/9") == /run/kura-key-service/writers/lease.lock ]] &&
        ss -H -ltnp '( sport = :443 )' | grep -F "pid=$main," >/dev/null; then
        break
    fi
    sleep 1
done
test "$main" -gt 1
test "$(readlink "/proc/$main/fd/9")" = /run/kura-key-service/writers/lease.lock
test "$(cat "/proc/$main/cgroup")" = "0::$(systemctl show -P ControlGroup kura.service)"
test "$(awk '/^Uid:/{print $2}' "/proc/$main/status")" = "$(id -u kurad)"
test "$(systemctl show -P MainPID NetworkManager.service)" = 3695
test "$(nmcli -g GENERAL.CON-UUID device show y229edit)" = f50f892a-78c7-477f-bdcd-9f54e0dae7c4
test "$(nmcli -g IP4.ADDRESS device show y229edit)" = 203.0.113.3/24
ss -H -ltnp '( sport = :443 )' | grep -F "pid=$main,"
systemctl is-active kura.service NetworkManager.service kura-management-agent-v2.service named.service kura-dhcp.service
systemctl show -p MainPID -p InvocationID -p NRestarts kura.service kura-management-agent-v2.service NetworkManager.service named.service kura-dhcp.service
sha256sum --strict -c retained-before.sha256
