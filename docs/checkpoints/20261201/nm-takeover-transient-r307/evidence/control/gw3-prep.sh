set -euo pipefail
umask 077
mkdir -p /srv/yofc-r307 && cd /srv/yofc-r307
stat -c '%d:%i' / > root; sha256sum /etc/machine-id > machine.sha256; cat /proc/sys/kernel/random/boot_id > boot.id
python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])' > initialization.id
ip netns add r307-lan; ip link add y307trunk type veth peer name trunkpeer netns r307-lan; ip -n r307-lan link set lo up; ip -n r307-lan link set trunkpeer up; ip link set y307trunk up
ip -n r307-lan link add link trunkpeer name lan307 type vlan id 1307; ip -n r307-lan link set lan307 up
ip -n r307-lan addr add 192.0.2.10/24 dev lan307; ip -n r307-lan addr add 2001:db8:307:1::10/64 dev lan307
cat > /etc/NetworkManager/conf.d/90-r307-fixture.conf <<'NM'
[main]
no-auto-default=*

[device-r307-links]
match-device=interface-name:y307trunk
managed=1
NM
systemctl start systemd-udevd-control.socket systemd-udevd-kernel.socket
systemctl is-active r307-udev >/dev/null 2>&1 || systemd-run --unit=r307-udev --property=Type=notify /usr/lib/systemd/systemd-udevd
for i in $(seq 1 16); do test -S /run/udev/control && break; sleep 1; done
udevadm trigger --type=devices --action=add --settle /sys/class/net/y307trunk; systemctl restart NetworkManager; sleep 3
nmcli connection add type ethernet ifname y307trunk con-name parent-y307trunk ipv4.method disabled ipv6.method disabled >/dev/null; nmcli --wait 12 connection up parent-y307trunk >/dev/null
install -d -o root -g root -m755 /etc/kura-startup; profile="profile-$(cat /proc/sys/kernel/random/uuid)"; echo "$profile" > source-profile.id
printf '%s\n' '-Dkura.home=/opt/eclipse/kura' "-Dkura.management.ordinary.profile.id=$profile" '-Dkura.management.ordinary.verification.enabled=true' > /etc/kura-startup/nm-owner.jvm.args; chmod 644 /etc/kura-startup/nm-owner.jvm.args
systemctl restart kura.service; for i in $(seq 1 60); do s=$(curl -k -s -o /dev/null -w "%{http_code}" --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done; echo "kura gwt $s"
dpkg -i /home/*/r307-observer.deb 2>&1 | tail -1
install -d -m 700 /etc/kura-management-nm-observer; printf '{"schemaVersion":1,"interfaces":["y307vlan","y307wan","y307trunk"]}\n' > /etc/kura-management-nm-observer/config.json
systemctl start kura-management-nm-observer.socket kura-management-nm-writer.socket
/usr/sbin/kura-agent-setup provision-nm-writer-root --initialization-id "$(cat initialization.id)"
echo "prereqs done"
