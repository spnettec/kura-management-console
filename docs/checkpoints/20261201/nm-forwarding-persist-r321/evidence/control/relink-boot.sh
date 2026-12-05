#!/bin/bash
# Relink the R292 veth/netns fixtures in a new Linux boot (an OrbStack guest has no udevd until its sockets are started).
set -euo pipefail
cd /srv/yofc-r321b
test "$(stat -c %d:%i /)" = "$(cat root)"
if ! ip -br link | grep -q y289trunk; then
    for pair in 'y289trunk r297-v6 wire6' 'y289trunk4 r297-v4 raw4' 'y289wanpar r297-wan rawup'; do
        read -r gw ns peer <<< "$pair"
        ip netns add "$ns"; ip link add "$gw" type veth peer name "$peer" netns "$ns"
        ip -n "$ns" link set lo up; ip -n "$ns" link set "$peer" up; ip link set "$gw" up
    done
    ip -n r297-v6 link add link wire6 name vlan235 type vlan id 235; ip -n r297-v6 addr add 2001:db8:235::20/64 dev vlan235; ip -n r297-v6 link set vlan235 up
    ip -n r297-v4 link add link raw4 name wire4 type vlan id 236; ip -n r297-v4 link set wire4 up
    ip -n r297-v4 link add link raw4 name edit238 type vlan id 238; ip -n r297-v4 addr add 203.0.113.20/24 dev edit238; ip -n r297-v4 link set edit238 up
    ip -n r297-wan link add link rawup name upstream type vlan id 237; ip -n r297-wan link set upstream up; ip -n r297-wan addr add 198.51.100.2/24 dev upstream; ip -n r297-wan addr add 2001:db8:235:237::2/64 dev upstream; ip -n r297-wan link add link rawup name upstream2 type vlan id 239; ip -n r297-wan link set upstream2 up; ip -n r297-wan addr add 198.51.100.66/24 dev upstream2
fi
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket
systemctl is-active r297-udev >/dev/null 2>&1 || systemd-run --unit=r297-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
test -S /run/udev/control
for interface in y289trunk y289trunk4 y289wanpar; do
    test -f "/run/udev/data/n$(cat "/sys/class/net/$interface/ifindex")" && continue
    udevadm trigger --type=devices --action=add --settle "/sys/class/net/$interface"
    test -f "/run/udev/data/n$(cat "/sys/class/net/$interface/ifindex")"
done
if ! systemctl is-active r297-upstream >/dev/null 2>&1; then
    systemd-run --unit=r297-upstream /usr/sbin/ip netns exec r297-wan /usr/sbin/dnsmasq --keep-in-foreground --no-resolv --no-hosts --bind-interfaces --listen-address=198.51.100.2 --address=/r297.test/203.0.113.235 --address=/r297.test/2001:db8:ffff::235 --log-queries --log-facility=- 2>&1 | tail -1
fi
systemctl is-active r297-upstream
for i in $(seq 1 40); do n=$(nmcli -t -f NAME,DEVICE,STATE con show | grep -c "y289.*:activated$" || true); test "$n" = 5 && break; sleep 2; done
test "$n" = 5
nmcli -t -f NAME,DEVICE,STATE con show | grep y289
systemctl show -P MainPID NetworkManager.service > nm.pid; cat nm.pid
nmcli -g GENERAL.CON-UUID device show y289edit > edit.uuid; cat edit.uuid
systemctl mask --now dnsmasq.service >/dev/null 2>&1 || true; echo "dnsmasq $(systemctl is-enabled dnsmasq.service 2>/dev/null) $(systemctl is-active dnsmasq.service)"
systemctl show kura.service kura-management-nm-firewall-boot.service kura-management-agent-v2.service -p Id -p ActiveState -p MainPID | paste -sd' '

