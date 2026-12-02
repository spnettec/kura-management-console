#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r122-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r122
secondary=$(cat secondary)
primary=$(cat primary)
[[ "$secondary" != "$primary" && "$(cat "/sys/class/net/$secondary/address")" = "$2" ]]
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
scope=/etc/systemd/network/05-r122-secondary-unmanaged.network
grep -Fx "MACAddress=$2" "$scope"
grep -Fx 'Unmanaged=yes' "$scope"
kernel=$(uname -r)
initrd="/boot/initrd.img-$kernel"
backup="evidence/initrd-before-$kernel.img"
candidate="/boot/.yofc-r122-initrd-$kernel"
config=/etc/dracut.conf.d/96-yofc-r122-network-scope.conf
test -f "$initrd" && test ! -L "$initrd"
test ! -e "$backup" && test ! -e "$config" && test ! -e "$candidate"
cp -p "$initrd" "$backup"
sha256sum "$initrd" "$backup"
printf 'install_items+=" %s "\n' "$scope" >"$config"
chmod 644 "$config"
dracut --force "$candidate" "$kernel"
lsinitrd "$candidate" "$scope" | cmp - "$scope"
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
sha256sum "$initrd" "$scope" "$config"
lsinitrd "$initrd" "$scope" | cmp - "$scope"
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
printf 'Installed a boot image with the isolation rule; generic early DHCP for other links retained\n'
