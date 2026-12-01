set -eu
r=.management-restart-20261201/legacy-resume-r78
out=/var/tmp/r78
test "$(hostname)" = yofc-legacy-resume-r78-20261202
test ! -e /etc/kura-management-agent/.identity-installing
test ! -e /etc/kura-management-agent/agent.pem
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
digest=$(python3 -c 'import json;print(json.load(open("/var/tmp/r78/review.json"))["bundleSha256"])')
(cd /etc/kura-management-agent && sha256sum -c "$out/original.sha256")
sha256sum /var/lib/kura-management-agent/remote-management.json > "$out/remote.sha256"
rc=0
python3 -I "$r/control/interrupt.py" "$digest" || rc=$?
echo "import_rc=$rc"
test "$rc" = 137
etc=/etc/kura-management-agent
test -e "$etc/ca.pem"
test ! -e "$etc/agent.pem"
test ! -e "$etc/agent.key"
cmp "$etc/agent.env" "$etc/local-enrollment-before.env"
cat /proc/sys/kernel/random/boot_id
/usr/sbin/kura-agent-setup inspect-local-import
