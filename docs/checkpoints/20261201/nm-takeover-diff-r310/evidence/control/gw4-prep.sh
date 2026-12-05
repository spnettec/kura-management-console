set -euo pipefail
umask 077
mkdir -p /srv/yofc-r310 && cd /srv/yofc-r310
stat -c '%d:%i' / > root; sha256sum /etc/machine-id > machine.sha256; cat /proc/sys/kernel/random/boot_id > boot.id
python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])' > initialization.id
ip netns add r310-lan; ip link add y310trunk type veth peer name trunkpeer netns r310-lan; ip -n r310-lan link set lo up; ip -n r310-lan link set trunkpeer up; ip link set y310trunk up
ip -n r310-lan link add link trunkpeer name lan307 type vlan id 1310; ip -n r310-lan link set lan307 up
ip -n r310-lan addr add 192.0.2.10/24 dev lan307; ip -n r310-lan addr add 2001:db8:307:1::10/64 dev lan307
cat > /etc/NetworkManager/conf.d/90-r310-fixture.conf <<'NM'
[main]
no-auto-default=*

[device-r310-links]
match-device=interface-name:y310trunk
managed=1
NM
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket
systemctl is-active r310-udev >/dev/null 2>&1 || systemd-run --unit=r310-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
udevadm trigger --type=devices --action=add --settle /sys/class/net/y310trunk; systemctl restart NetworkManager; sleep 3
nmcli connection add type ethernet ifname y310trunk con-name parent-y310trunk ipv4.method disabled ipv6.method disabled >/dev/null; nmcli --wait 12 connection up parent-y310trunk >/dev/null
install -d -o root -g root -m755 /etc/kura-startup; profile="profile-$(cat /proc/sys/kernel/random/uuid)"; echo "$profile" > source-profile.id
printf '%s\n' '-Dkura.home=/opt/eclipse/kura' "-Dkura.management.ordinary.profile.id=$profile" '-Dkura.management.ordinary.verification.enabled=true' > /etc/kura-startup/nm-owner.jvm.args; chmod 644 /etc/kura-startup/nm-owner.jvm.args
systemctl restart kura.service; for i in $(seq 1 60); do s=$(curl -k -s -o /dev/null -w "%{http_code}" --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done; echo "kura gwt $s"
dpkg -i /home/*/r310-observer.deb 2>&1 | tail -1
install -d -m 700 /etc/kura-management-nm-observer; printf '{"schemaVersion":1,"interfaces":["y310vlan","y310wan","y310trunk"]}\n' > /etc/kura-management-nm-observer/config.json
systemctl start kura-management-nm-observer.socket kura-management-nm-writer.socket
/usr/sbin/kura-agent-setup provision-nm-writer-root --initialization-id "$(cat initialization.id)"
echo "prereqs done"
