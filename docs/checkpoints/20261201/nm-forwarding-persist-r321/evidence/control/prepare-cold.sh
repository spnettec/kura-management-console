set -euo pipefail
umask 077
cd /srv/yofc-r321b
test "$(hostname)" = yofc-gw-6
cat /proc/sys/kernel/random/boot_id > boot-owned.id
cmp boot.id boot-owned.id && exit 3 || true
root=/var/lib/kura-management-nm-writer
test -s operation.id
test -e "$root/nm-ownership/$(cat operation.id).lease.json"
test "$(stat -c %d:%i /)" = "$(cat root)"
test ! -e "$root/firewall/boot-restore"
test "$(systemctl is-enabled kura-management-nm-firewall-boot.service || :)" = disabled
test "$(systemctl is-active kura || :)" = inactive
test "$(systemctl show -P MainPID kura)" = 0
action=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${action[@]}" review
"${action[@]}" original
"${action[@]}" original-networking-baseline | head -c 600; echo
rc=0; "${action[@]}" restore > same-epoch-restore.log 2>&1 || rc=$?
printf 'Original same-epoch restore exit %s\n' "$rc"; cat same-epoch-restore.log
test "$rc" != 0
test ! -e "$root/firewall/boot-restore"
# R318 defect: the imported policy needs IPv6 forwarding on every boot; Kura's ordinary runtime value is 1 now,
# but nothing persisted it (R318 cold boot was refused for exactly that).
cat /proc/sys/net/ipv4/ip_forward /proc/sys/net/ipv6/conf/all/forwarding | paste -sd' '
test ! -e /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf
test "$(systemctl is-enabled kura-management-nm-writer.socket || :)" = disabled
"${action[@]}" persist-boot-prerequisites > boot-prerequisites.json
cat boot-prerequisites.json; echo
"${action[@]}" persist-boot-prerequisites > boot-prerequisites-again.json
python3 -c 'import json; a=json.load(open("boot-prerequisites.json")); b=json.load(open("boot-prerequisites-again.json")); assert a["sysctlFileRewritten"] and not b["sysctlFileRewritten"] and len(b["unitsEnabledNow"])==0 and a["sysctlFileSha256"]==b["sysctlFileSha256"]; print("idempotent", a["sysctlFileSha256"][:16])'
stat -c '%a %U:%G %n' /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf; test "$(stat -c %U:%G /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf)" = root:root
cat /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf
sha256sum /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf
systemctl is-enabled kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket | tr '\n' ' '; echo
printf 'Staged next boot with committed operation %s\n' "$(cat operation.id)"
stat -c 'System Root %d:%i' /; stat -c 'Writer Root %d:%i' "$root"
sha256sum "$root/nm-ownership/$(cat operation.id).lease.json" "$root"/nm/history/*.receipt.json 2>/dev/null | cut -c1-120 || true
nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show kura-y289edit-connection
