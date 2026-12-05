set -euo pipefail
cd /srv/yofc-r304
ip netns add r304-trunk; ip link add y304trunk type veth peer name trunkpeer netns r304-trunk; ip -n r304-trunk link set lo up; ip -n r304-trunk link set trunkpeer up; ip link set y304trunk up
sed -i 's/interface-name:y304lan/interface-name:y304lan;interface-name:y304trunk/' /etc/NetworkManager/conf.d/90-r304-fixture.conf
udevadm trigger --type=devices --action=add --settle /sys/class/net/y304trunk; systemctl restart NetworkManager; sleep 3
test "$(nmcli -g GENERAL.NM-MANAGED device show y304trunk)" = yes
nmcli connection add type ethernet ifname y304trunk con-name parent-y304trunk ipv4.method disabled ipv6.method disabled >/dev/null; nmcli --wait 12 connection up parent-y304trunk >/dev/null
nmcli -g GENERAL.STATE device show y304trunk
python3 vlan-test.py
bash session.sh r305bis put-r305vlan.json 2>&1 | grep -E "^put" | paste -sd' '; head -c 300 write-r305bis.json; echo
sleep 20; nmcli -t -f NAME,DEVICE,STATE con show | grep -v "^lo" | paste -sd' '; systemctl is-active kura-dhcp named kura | paste -sd' '
python3 review-only.py | cut -c1-400
