set -eu
systemctl stop kura-management-agent
cat /proc/sys/kernel/random/boot_id
cd /etc/kura-management-agent
sha256sum -c /var/tmp/r78/original.sha256
sha256sum -c /var/tmp/r78/remote.sha256
/usr/sbin/kura-agent-setup inspect-local-import
if /usr/sbin/kura-agent-setup finish-local-import --operation 00000000-0000-4000-8000-000000000001; then exit 1; else echo wrong_operation_rc=$?; fi
test ! -e agent.pem
test ! -e agent.key
