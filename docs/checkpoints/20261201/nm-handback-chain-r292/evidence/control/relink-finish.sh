#!/bin/bash
# Complete relink.sh in a boot whose first attempt created the netns/veth fixtures and stopped at the absent udevd control socket.
set -euo pipefail
cd /srv/yofc-r289
test "$(cat /proc/sys/kernel/random/boot_id)" != "$(cat boot-owned.id)"
test "$(stat -c %d:%i /)" = "$(cat root)"
ip -br link | grep -q y289trunk
ip netns list | grep -q r289-wan
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket
systemctl is-active r289-udev >/dev/null 2>&1 || systemd-run --unit=r289-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
test -S /run/udev/control
for interface in y289trunk y289trunk4 y289wanpar; do
    udevadm trigger --type=devices --action=add --settle "/sys/class/net/$interface"
    test -f "/run/udev/data/n$(cat "/sys/class/net/$interface/ifindex")"
done
systemd-run --unit=r289-upstream /usr/sbin/ip netns exec r289-wan /usr/sbin/dnsmasq --keep-in-foreground --no-resolv --no-hosts --bind-interfaces --listen-address=198.51.100.2 --address=/r289.test/203.0.113.235 --address=/r289.test/2001:db8:ffff::235 --log-queries --log-facility=- 2>&1 | tail -1; systemctl is-active r289-upstream
sleep 5
nmcli -t -f NAME,DEVICE,STATE con show | grep y289
ip -n r289-v4 -br addr; ip -n r289-v6 -br addr; ip -n r289-wan -br addr
