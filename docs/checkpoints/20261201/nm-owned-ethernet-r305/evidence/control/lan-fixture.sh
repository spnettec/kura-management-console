set -euo pipefail
umask 077
mkdir -p /srv/yofc-r304 && cd /srv/yofc-r304
stat -c '%d:%i' / > root; sha256sum /etc/machine-id > machine.sha256; cat /proc/sys/kernel/random/boot_id > boot.id
python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])' > initialization.id
ip netns add r304-lan; ip link add y304lan type veth peer name lanpeer netns r304-lan
ip -n r304-lan link set lo up; ip -n r304-lan link set lanpeer up; ip link set y304lan up
ip -n r304-lan addr add 192.0.2.10/24 dev lanpeer; ip -n r304-lan addr add 2001:db8:304:1::10/64 dev lanpeer
cat > /etc/NetworkManager/conf.d/90-r304-fixture.conf <<'NM'
[main]
no-auto-default=*

[device-r304-links]
match-device=interface-name:y304lan
managed=1
NM
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket
systemctl is-active r304-udev >/dev/null 2>&1 || systemd-run --unit=r304-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
udevadm trigger --type=devices --action=add --settle /sys/class/net/y304lan
systemctl restart NetworkManager
test "$(nmcli -g GENERAL.NM-MANAGED device show y304lan)" = yes
cp /root/r304/source-profile.id source-profile.id
echo "fixture ok: y304lan managed, netns r304-lan, root $(cat root), init $(cat initialization.id), profile $(cat source-profile.id)"
