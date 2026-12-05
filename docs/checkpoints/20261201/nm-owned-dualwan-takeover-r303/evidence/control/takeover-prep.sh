set -euo pipefail
umask 077
cd /srv/yofc-r277
test "$(stat -c %d:%i /)" = "$(cat root)"
echo "5ee8ba4b-c005-4623-80fa-9e30566b7a47" > initialization.id
sha256sum /etc/machine-id > machine.sha256
cat /proc/sys/kernel/random/boot_id > boot.id
install -d -o root -g root -m755 /etc/kura-startup
profile="profile-$(cat /proc/sys/kernel/random/uuid)"
printf '%s\n' "$profile" > source-profile.id
printf '%s\n' '-Dkura.home=/opt/eclipse/kura' "-Dkura.management.ordinary.profile.id=$profile" '-Dkura.management.ordinary.verification.enabled=true' > /etc/kura-startup/nm-owner.jvm.args
chmod 644 /etc/kura-startup/nm-owner.jvm.args
systemctl restart kura.service
for i in $(seq 1 60); do s=$(curl -k -s -o /dev/null -w "%{http_code}" --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done
echo "kura restarted with ordinary profile $profile: gwt https $s"
p=$(systemctl show -p MainPID --value kura); echo "Main $p profile-arg: $(tr '\0' ' ' < /proc/$p/cmdline | grep -o 'ordinary.profile.id=[^ ]*')"
# observer companion paired with the installed agent
dpkg-deb -f observer.deb Version | grep -F "$(dpkg-query -W -f='${Version}' kura-management-agent | cut -d~ -f2 | cut -d. -f2)"
dpkg -i observer.deb 2>&1 | tail -1
install -d -m 700 /etc/kura-management-nm-observer
(set -C; printf '%s\n' '{"schemaVersion":1,"interfaces":["y277lan","y277wan1","y277wan2"]}' > /etc/kura-management-nm-observer/config.json)
nmcli -g GENERAL.CON-UUID device show y277wan1 > wan1.uuid; nmcli -g GENERAL.CON-UUID device show y277lan > lan.uuid
systemctl is-active kura-dhcp named NetworkManager kura-management-agent-v2 | paste -sd' '
ls /etc/kura/network-owner-agent /etc/kura/firewall-owner-agent 2>&1 | head -2 || true
