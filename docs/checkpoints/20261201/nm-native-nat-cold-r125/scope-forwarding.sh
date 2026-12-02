#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r124-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(stat -c '%d:%i' /)" = 2050:2
cd /srv/yofc-r124
writer=/var/lib/kura-management-nm-writer
test "$(stat -c '%d:%i' "$writer")" = 2050:2884875
test "$(cat operation.id)" = 8bb43147-4c86-47ed-9205-ae7fcf3ca30d
test ! -e "$writer/nm/transaction.json"
printf '%s  %s\n' 68c285639e0b64eb791c5e78982f822efcbc2f5c98d7f5dfa1c7fd54f3823738 "$writer/nm/nat-confirmed.json" |
    sha256sum -c
for role in lan wan; do
    if test "$role" = lan; then dev=$(cat secondary); ip=192.0.2.12; else dev=$(cat wan); ip=198.51.100.10; fi
    test "$(nmcli -g GENERAL.CON-UUID device show "$dev")" = "$(cat "$role.profile")"
    test "$(nmcli -g IP4.ADDRESS device show "$dev")" = "$ip/24"
done
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
systemctl show systemd-sysctl.service -p ActiveState -p Result -p ExecMainStatus -p ExecMainStartTimestampMonotonic
printf 'Kernel IPv4 forwarding before owner file '; cat /proc/sys/net/ipv4/ip_forward
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 0
config=/etc/sysctl.d/97-yofc-r125-fixture-ipv4-forwarding.conf
test ! -e "$config" && test ! -L "$config"
printf '%s\n' '# R125 isolated NAT fixture. IPv4 routing is an explicit system-owner setting.' 'net.ipv4.ip_forward = 1' >"$config"
chmod 644 "$config"
sha256sum "$config"
/usr/lib/systemd/systemd-sysctl --cat-config | awk '/^# .*yofc-r125-fixture-ipv4-forwarding/ {seen=1; print; next} seen && /^net.ipv4.ip_forward/ {print; found=1; exit} END {exit(!found)}'
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 0
printf 'System owner file only; active kernel untouched pending next cold boot\n'
