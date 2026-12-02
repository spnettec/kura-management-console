#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r124-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r124
sha256sum -c nat-fixture.sha256
primary=$(cat primary)
lan=$(cat secondary)
wan=$(cat wan)
test "$primary" != "$lan" && test "$primary" != "$wan" && test "$lan" != "$wan"
test ! -e /var/lib/kura-management-nm-writer
fixture=/opt/eclipse/kura/data/r124-acceptance
test ! -e "$fixture"
install -d -m750 -o root -g kurad "$fixture"
chown kurad "$fixture"
install -m644 -o root -g root nat-fixture.jar "$fixture/nat-fixture.jar"
printf 'primary=%s\nlan=%s\nwan=%s\n' "$primary" "$lan" "$wan" >"$fixture/role-input.properties"
chmod 644 "$fixture/role-input.properties"
for role in lan wan; do
    if test "$role" = lan; then dev=$lan; ip=192.0.2.10; name=r124-paired-source; else dev=$wan; ip=198.51.100.10; name=r124-isolated-wan; fi
    nmcli connection add type ethernet ifname "$dev" con-name "$name" connection.autoconnect yes \
        ipv4.method manual ipv4.addresses "$ip/24" ipv4.never-default yes \
        ipv4.ignore-auto-dns yes ipv4.ignore-auto-routes yes ipv6.method disabled
    nmcli --wait 20 connection up id "$name" ifname "$dev"
    nmcli -g connection.uuid connection show "$name" > "$role.profile"
done
iptables-save -t nat > evidence/legacy-before-roles.nft
cat /proc/sys/net/ipv4/ip_forward > evidence/forwarding-before-roles.txt
python3 -B gogo-role-install.py install
for attempt in $(seq 1 40); do
    if test -s "$fixture/role-failure.txt" || test -s "$fixture/role-result.txt"; then break; fi
    sleep 1
done
if test -s "$fixture/role-failure.txt"; then cat "$fixture/role-failure.txt"; exit 32; fi
test -s "$fixture/role-result.txt"
cat "$fixture/role-result.txt"
python3 -B gogo-role-install.py uninstall
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
iptables-save -t nat > evidence/legacy-after-roles.nft
sha256sum evidence/legacy-{before,after}-roles.nft
printf 'Forwarding IPv4 '; cat /proc/sys/net/ipv4/ip_forward
printf 'Actual configured legacy NAT before adoption\n'
iptables -w -t nat -S | awk -v l="$lan" -v w="$wan" 'index($0,l) || index($0,w) || /MASQUERADE/'
for role in lan wan; do
    if test "$role" = lan; then dev=$lan; ip=192.0.2.10; else dev=$wan; ip=198.51.100.10; fi
    test "$(nmcli -g GENERAL.CON-UUID device show "$dev")" = "$(cat "$role.profile")"
    test "$(nmcli -g IP4.ADDRESS device show "$dev")" = "$ip/24"
done
