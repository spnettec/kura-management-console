#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = "$2"
test "$(stat -c '%d:%i' /)" = 2050:2
cd /srv/yofc-r128
writer=/var/lib/kura-management-nm-writer
test "$(stat -c '%d:%i' "$writer")" = 2050:2884301
test "$(cat operation.id)" = dd550f7f-6ca7-4fbd-97a3-ee8b456aaeb0
test "$(cat matrix-operation.id)" = ccac49d2-b2b7-4b33-a27a-1157ef590ebe
test ! -e "$writer/nm/transaction.json"
sha256sum --strict -c evidence/cold-original.sha256
test "$(systemctl show -P Result kura.service)" = exec-condition
test "$(systemctl is-enabled kura-management-nm-firewall-boot.service || :)" = disabled
install -d -m700 evidence/r128-cold
primary=$(cat primary)
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
scopes=()
while read -r role device mac; do
    test "$device" != "$primary"
    test "$(cat "/sys/class/net/$device/address")" = "$mac"
    scope="/etc/systemd/network/04-r128-$role.network"
    grep -Fx "MACAddress=$mac" "$scope"
    grep -Fx 'Unmanaged=yes' "$scope"
    scopes+=("$scope")
done <links.tsv
test "${#scopes[@]}" = 3
kernel=$(uname -r)
initrd="/boot/initrd.img-$kernel"
backup="evidence/r128-cold/initrd-before-$kernel.img"
candidate="/boot/.yofc-r128-initrd-$kernel"
config=/etc/dracut.conf.d/96-yofc-r128-network-scope.conf
test -f "$initrd" && test ! -L "$initrd"
test ! -e "$backup" && test ! -e "$config" && test ! -e "$candidate"
cp -p "$initrd" "$backup"
sha256sum "$initrd" "$backup"

{
    printf 'install_items+="'
    printf ' %s' "${scopes[@]}"
    printf ' "\n'
} >"$config"
chmod 644 "$config"
dracut --force "$candidate" "$kernel"
for scope in "${scopes[@]}"; do lsinitrd "$candidate" "$scope" | cmp - "$scope"; done
list_modules() { lsinitrd -m "$1" | awk '/^dracut modules:$/{found=1;next} found && /^[a-z0-9_-]+$/{print}'; }
for module in dyn-netconf systemd-networkd rootfs-block; do
    test "$(list_modules "$candidate" | grep -cx "$module")" = 1
done
lsinitrd "$candidate" /usr/lib/dracut/dracut-default.network |
    cmp - <(lsinitrd "$backup" /usr/lib/dracut/dracut-default.network)
cmp -s "$backup" "$initrd"
chmod --reference="$initrd" "$candidate"
chown --reference="$initrd" "$candidate"
sync -f "$candidate"
mv -T "$candidate" "$initrd"
sync -f "$initrd"
sha256sum "$initrd" "${scopes[@]}" "$config"
for scope in "${scopes[@]}"; do lsinitrd "$initrd" "$scope" | cmp - "$scope"; done
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
systemctl enable kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
systemctl is-enabled kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service kura.service kura-management-agent-v2.service
printf 'All three origin profiles isolated from early DHCP and vendor boot units enabled; no transaction replay\n'
