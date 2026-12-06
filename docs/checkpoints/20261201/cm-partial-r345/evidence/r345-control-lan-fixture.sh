set -euo pipefail
umask 077
test "$(hostname)" = yofc-gw-19
cd /srv/yofc-r345
set -C
stat -c '%d:%i' / > root
sha256sum /etc/machine-id > machine.sha256
cat /proc/sys/kernel/random/boot_id > boot.id
findmnt -no FSTYPE,OPTIONS /tmp
ip -j link | python3 -c 'import json,sys; names=[i["ifname"] for i in json.load(sys.stdin)]; assert "eth0" in names and not any(n.startswith("y289") for n in names), names'
for pair in 'y289trunk r297-v6 wire6' 'y289trunk4 r297-v4 raw4' 'y289wanpar r297-wan rawup'; do
    read -r gw ns peer <<< "$pair"
    ip netns add "$ns"
    ip link add "$gw" type veth peer name "$peer" netns "$ns"
    ip -n "$ns" link set lo up
    ip -n "$ns" link set "$peer" up
    ip link set "$gw" up
done
ip -n r297-v6 link add link wire6 name vlan235 type vlan id 235
ip -n r297-v6 addr add 2001:db8:235::20/64 dev vlan235
ip -n r297-v6 link set vlan235 up
ip -n r297-v4 link add link raw4 name wire4 type vlan id 236
ip -n r297-v4 link set wire4 up
ip -n r297-v4 link add link raw4 name edit238 type vlan id 238
ip -n r297-v4 addr add 203.0.113.20/24 dev edit238
ip -n r297-v4 link set edit238 up
ip -n r297-wan link add link rawup name upstream type vlan id 237
ip -n r297-wan link set upstream up
ip -n r297-wan addr add 198.51.100.2/24 dev upstream
ip -n r297-wan addr add 2001:db8:235:237::2/64 dev upstream
ip -n r297-wan link add link rawup name upstream2 type vlan id 239; ip -n r297-wan link set upstream2 up
ip -n r297-wan addr add 198.51.100.66/24 dev upstream2
systemctl stop kura
test -s /etc/resolv.conf
cat > /etc/NetworkManager/conf.d/90-r297-fixture.conf <<'NM'
[main]
no-auto-default=*
dns=default
rc-manager=file

[device-r297-links]
match-device=interface-name:y289trunk;interface-name:y289trunk4;interface-name:y289wanpar
managed=1
NM
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket
systemd-run --unit=r297-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
test -S /run/udev/control
for interface in y289trunk y289trunk4 y289wanpar; do
    udevadm trigger --type=devices --action=add --settle "/sys/class/net/$interface"
    test -f "/run/udev/data/n$(cat "/sys/class/net/$interface/ifindex")"
done
systemctl restart NetworkManager
for interface in y289trunk y289trunk4 y289wanpar; do
    test "$(nmcli -g GENERAL.NM-MANAGED device show "$interface")" = yes
    nmcli connection add type ethernet ifname "$interface" con-name "parent-$interface" ipv4.method disabled ipv6.method disabled
    nmcli --wait 12 connection up "parent-$interface"
done
ip -j route show default | python3 -c 'import json,sys; rows=json.load(sys.stdin); assert all(r["dev"]=="eth0" for r in rows), rows'
test "$(ip -6 -j route show default | python3 -c 'import json,sys; print([r for r in json.load(sys.stdin) if r.get("dev")!="eth0"])')" = '[]'
for ns in r297-v4 r297-v6 r297-wan; do
    printf '%s %s\n' "$ns" "$(ip netns exec "$ns" readlink /proc/self/ns/net)"
    ip -n "$ns" -br addr
    test "$(ip -n "$ns" -j route show default)" = '[]'
done
nmcli device status
ip -br addr
nft list tables | tee nft-tables-at-fixture.txt; iptables -S | grep -c -- "-kura" | tee kura-chains-at-fixture.txt
systemctl start firewall.service
systemctl show firewall.service -p Result -p ExecMainStatus
if ! grep -Fq "$(hostname)" /etc/hosts; then
    printf '127.0.1.1 %s\n' "$(hostname)" >> /etc/hosts
fi
install -d -o root -g root -m755 /etc/kura-startup
profile="profile-$(cat /proc/sys/kernel/random/uuid)"
printf '%s\n' "$profile" > source-profile.id
printf '%s\n' '-Dkura.home=/opt/eclipse/kura' "-Dkura.management.ordinary.profile.id=$profile" \
    '-Dkura.management.ordinary.verification.enabled=true' > /etc/kura-startup/nm-owner.jvm.args
chmod 644 /etc/kura-startup/nm-owner.jvm.args
systemctl start kura
for attempt in $(seq 1 40); do
    status=$(curl -k -s -o /dev/null -w '%{http_code}' https://127.0.0.1/ || true)
    if test "$status" = 302 || test "$status" = 200; then break; fi
    sleep 1
done
test "$status" = 302 || test "$status" = 200
