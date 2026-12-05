set -euo pipefail
umask 077
cd /srv/yofc-r289
test "$(hostname)" = yofc-nm-btrfs-lock-r289-20261205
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
systemctl enable kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
systemctl is-enabled kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket | tr '\n' ' '; echo
printf 'Staged next boot with committed operation %s\n' "$(cat operation.id)"
stat -c 'System Root %d:%i' /; stat -c 'Writer Root %d:%i' "$root"
sha256sum "$root/nm-ownership/$(cat operation.id).lease.json" "$root"/nm/history/*.receipt.json | cut -c1-120
nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show kura-y289edit-connection
