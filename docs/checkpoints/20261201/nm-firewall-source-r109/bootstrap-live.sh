#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-firewall-source-r109-20261202
cd /srv/yofc-r109
primary=$(cat primary)
test "$(nmcli -g GENERAL.NM-MANAGED device show "$primary")" = no
test "$(systemctl is-enabled firewall.service || :)" = disabled
test "$(systemctl is-active firewall.service || :)" = inactive
for f in /etc/sysconfig/iptables /etc/sysconfig/ip6tables /etc/init.d/firewall_cust /etc/kura/firewall-owner-agent /opt/eclipse/kura/framework/firewall-owner-agent /var/lib/kura-legacy-firewall/boot-restore/pending.json; do
    test ! -e "$f" && test ! -L "$f"
done
test -z "$(find /var/lib/kura-legacy-firewall/publication -maxdepth 1 -mindepth 1 -print -quit)"
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
before=$(systemctl show -P MainPID kura.service)
test "$before" -gt 1
# Keep access to the fresh disposable VM across the initial INPUT policy
# change with one scoped watchdog rule for this host's existing SSH client.
peer=$(ss -Hnt state established '( sport = :22 )' | awk 'NR==1 {sub(/:[0-9]+$/,"",$NF); print $NF}')
python3 - "$peer" <<'PY'
import ipaddress,sys
ipaddress.IPv4Address(sys.argv[1])
PY
rule=(-i "$primary" -s "$peer/32" -p tcp --dport 22 -m comment --comment r109-local-test-ssh -j ACCEPT)
! iptables -C INPUT "${rule[@]}" 2>/dev/null
iptables -I INPUT 1 "${rule[@]}"
systemctl stop kura.service
systemctl start firewall.service
systemctl show firewall.service -p Result -p ExecMainStatus -p ActiveState
find /var/lib/kura-legacy-firewall/boot-restore -maxdepth 1 -type f -printf '%f\n' | sort
systemctl start kura.service
sleep 10
systemctl is-active kura.service NetworkManager.service kura-management-agent-v2.service
main=$(systemctl show -P MainPID kura.service)
test "$main" -gt 1 && test "$main" != "$before"
test "$(readlink "/proc/$main/fd/9")" = /run/kura-key-service/writers/lease.lock
printf 'Main %s -> %s; boot %s\n' "$before" "$main" "$(cat /proc/sys/kernel/random/boot_id)"
awk '/^Uid:|^CapEff:|^NoNewPrivs:/{print}' "/proc/$main/status"
for tool in iptables-save ip6tables-save; do
    "$tool" | awk '/^\*/ || /^:INPUT |^:OUTPUT |^:FORWARD / || /^:input-kura |^:forward-kura / {print}'
done
for f in /var/lib/kura-legacy-firewall/rules/{iptables,ip6tables}; do
    test -s "$f"
    sha256sum "$f"
done
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
printf 'Firewall options remain explicitly disabled for boot.\n'
test "$(systemctl is-enabled firewall.service || :)" = disabled
