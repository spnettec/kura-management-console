set -euo pipefail
umask 077
mkdir -p /root/r304 && mv /home/*/r304-observer.deb /root/r304/observer.deb && rmdir /home/*/r304-observer.deb 2>/dev/null || true
cd /root/r304
echo "sha256 $(sha256sum observer.deb | cut -c1-64)"
init=$(python3 -c 'import json; print(json.load(open("/var/lib/kura-management-agent-admin/initialization.json"))["operationId"])')
echo "initialization $init"
interfaces='["eth0"]'
echo "kura interfaces $interfaces"
install -d -o root -g root -m755 /etc/kura-startup
profile="profile-$(cat /proc/sys/kernel/random/uuid)"; echo "$profile" > /root/r304/source-profile.id
printf '%s\n' '-Dkura.home=/opt/eclipse/kura' "-Dkura.management.ordinary.profile.id=$profile" '-Dkura.management.ordinary.verification.enabled=true' > /etc/kura-startup/nm-owner.jvm.args
chmod 644 /etc/kura-startup/nm-owner.jvm.args
systemctl restart kura.service
for i in $(seq 1 60); do s=$(curl -k -s -o /dev/null -w "%{http_code}" --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done
echo "kura restarted with ordinary profile: gwt https $s"
dpkg -i observer.deb 2>&1 | tail -1
install -d -m 700 /etc/kura-management-nm-observer
(set -C; printf '{"schemaVersion":1,"interfaces":%s}\n' "$interfaces" > /etc/kura-management-nm-observer/config.json); cat /etc/kura-management-nm-observer/config.json
systemctl start kura-management-nm-observer.socket kura-management-nm-writer.socket
/usr/sbin/kura-agent-setup provision-nm-writer-root --initialization-id "$init"
test -z "$(ls -A /var/lib/kura-management-nm-writer)" && echo writer-root-empty
sleep 3
python3 /root/r304-review.py
