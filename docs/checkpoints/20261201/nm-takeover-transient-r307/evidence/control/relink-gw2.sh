set -euo pipefail
cd /srv/yofc-r306; test "$(stat -c %d:%i /)" = "$(cat root)"; cat /proc/sys/kernel/random/boot_id > boot.id
ip netns add r306-lan; ip link add y306trunk type veth peer name trunkpeer netns r306-lan; ip -n r306-lan link set lo up; ip -n r306-lan link set trunkpeer up; ip link set y306trunk up
ip -n r306-lan link add link trunkpeer name lan306 type vlan id 1306; ip -n r306-lan link set lan306 up
ip -n r306-lan addr add 192.0.2.10/24 dev lan306; ip -n r306-lan addr add 2001:db8:306:1::10/64 dev lan306
ip netns add r306-eth; ip link add y306eth type veth peer name ethpeer netns r306-eth; ip -n r306-eth link set lo up; ip -n r306-eth link set ethpeer up; ip link set y306eth up
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket; systemctl is-active r306-udev >/dev/null 2>&1 || systemd-run --unit=r306-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
for d in y306trunk y306eth; do udevadm trigger --type=devices --action=add --settle /sys/class/net/$d; done
systemctl restart NetworkManager; sleep 3
nmcli --wait 12 connection up parent-y306trunk >/dev/null 2>&1 || true
for i in $(seq 1 30); do n=$(nmcli -t -f NAME,DEVICE,STATE con show | grep -c "y306.*activated$" || true); test "$n" = 4 && break; sleep 2; done
nmcli -t -f NAME,DEVICE,STATE con show | grep -v "^lo" | paste -sd' '
