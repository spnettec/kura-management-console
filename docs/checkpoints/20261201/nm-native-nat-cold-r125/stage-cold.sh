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
sha256sum -c <<'SUMS'
867928ecd8709bfeceafb0ecb07a76b30a00db27f8e80cfbf83757bbb829a5bf  /var/lib/kura-management-nm-writer/nm-ownership/8bb43147-4c86-47ed-9205-ae7fcf3ca30d.lease.json
68c285639e0b64eb791c5e78982f822efcbc2f5c98d7f5dfa1c7fd54f3823738  /var/lib/kura-management-nm-writer/nm/nat-confirmed.json
516d6f24acb8aedc9a3e72cb32435705801498805cdf3728d1a4501018025597  /var/lib/kura-management-nm-writer/nm/history/a5fb502d-13d2-4c91-a2b0-0eb362bce589.receipt.json
abab179f0c4fcb48762bfc00d48a408c45262a0576b90ed5dfb67452a28cb9ae  /var/lib/kura-management-nm-writer/nm/history/052f8f6d-946c-48a8-a3fa-f6a178eda1c9.receipt.json
SUMS
install -d -m700 evidence/nat-cold-r125
printf 'Unarmed cold state, preserve actual services and two original profiles\n'
for service in kura.service kura-management-agent-v2.service kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service NetworkManager.service; do
    systemctl show "$service" -p Id -p UnitFileState -p ActiveState -p MainPID -p Result -p ExecCondition
 done
nft -j list ruleset | python3 -c 'import json,sys; rows=json.load(sys.stdin)["nftables"]; print([(row["table"]["family"],row["table"]["name"]) for row in rows if "table" in row])'
primary=$(cat primary)
secondary=$(cat secondary)
wan=$(cat wan)
[[ "$secondary" != "$primary" && "$wan" != "$primary" && "$secondary" != "$wan" ]]
test "$(cat "/sys/class/net/$secondary/address")" = "$3"
test "$(cat "/sys/class/net/$wan/address")" = "$4"
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
scopes=(/etc/systemd/network/05-r124-secondary-unmanaged.network /etc/systemd/network/05-r124-wan-unmanaged.network)
grep -Fx "MACAddress=$3" "${scopes[0]}"
grep -Fx "MACAddress=$4" "${scopes[1]}"
for scope in "${scopes[@]}"; do grep -Fx 'Unmanaged=yes' "$scope"; done
kernel=$(uname -r)
initrd="/boot/initrd.img-$kernel"
backup="evidence/nat-cold-r125/initrd-before-$kernel.img"
candidate="/boot/.yofc-r125-initrd-$kernel"
config=/etc/dracut.conf.d/96-yofc-r125-network-scope.conf
test -f "$initrd" && test ! -L "$initrd"
test ! -e "$backup" && test ! -e "$config" && test ! -e "$candidate"
cp -p "$initrd" "$backup"
sha256sum "$initrd" "$backup"
printf 'install_items+=" %s %s "\n' "${scopes[@]}" >"$config"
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
printf 'Both origin profiles isolated from early DHCP and vendor boot units enabled; no transaction replay\n'
