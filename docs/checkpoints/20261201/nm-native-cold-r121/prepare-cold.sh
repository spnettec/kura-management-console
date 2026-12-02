#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r121-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r121
root=/var/lib/kura-management-nm-writer
test -f operation.id
python3 -B persist-one.py
test ! -e "$root/nm/transaction.json"
test ! -e "$root/firewall/boot-restore"
test "$(nmcli -g connection.autoconnect connection show r121-paired-source)" = yes
test "$(systemctl is-enabled kura-management-nm-firewall-boot.service || :)" = disabled
action=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${action[@]}" review
"${action[@]}" original
"${action[@]}" original-networking-baseline
/usr/bin/python3 -I -B /opt/eclipse/kura/libexec/addons/networking/kura_firewall_boot.py shared-model |
    python3 -c 'import hashlib,json,sys; x=json.load(sys.stdin); assert set(x["models"])=={"ipv4","ipv6"}; assert all(hashlib.sha256(text.encode()).hexdigest()==x["modelSha256"][name] for name,text in x["models"].items()); print("Original Networking publication",x["rootScope"],x["modelSha256"])'
rc=0
"${action[@]}" restore > evidence/same-epoch-restore.log 2>&1 || rc=$?
printf 'Original same-epoch restore exit %s\n' "$rc"
cat evidence/same-epoch-restore.log
test "$rc" != 0
grep -F 'imported restore requires a new physical epoch' evidence/same-epoch-restore.log
test ! -e "$root/firewall/boot-restore"
systemctl enable kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
systemctl is-enabled kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
test "$(systemctl is-active kura-management-nm-firewall-boot.service || :)" = inactive
printf 'Staged next boot with committed operation %s\n' "$(cat operation.id)"
cat /proc/sys/kernel/random/boot_id
stat -c 'System Root %d:%i' /
stat -c 'Writer Root %d:%i' "$root"
sha256sum "$root/nm-ownership/$(cat operation.id).lease.json" "$root"/nm/history/*.receipt.json
nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show r121-paired-source
