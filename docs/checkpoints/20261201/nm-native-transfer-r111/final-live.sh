#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r111
test "$(hostname)" = yofc-nm-native-transfer-r111-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = c67f9cb6-337c-4430-bbbe-f833ad45a359
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
systemctl is-active kura.service kura-management-agent-v2.service NetworkManager.service kura-management-nm-writer.socket
test "$(systemctl is-enabled firewall.service || :)" = disabled
test ! -e /var/lib/kura-management-agent/nm-ownership
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
printf 'Original primary route matches; NetworkManager checkpoints 0\n'
test "$(nmcli -g GENERAL.CONNECTION device show "$(cat secondary)")" = r111-paired-source
printf 'Active secondary profile '; nmcli -g connection.uuid connection show r111-paired-source
printf 'Original native writer Root '; stat -c '%d:%i %u:%g:%a' /var/lib/kura-management-nm-writer
main="$(systemctl show -P MainPID kura.service)"
readlink "/proc/$main/fd/9"
awk '/^Uid:|^CapEff:|^CapBnd:|^NoNewPrivs:/' "/proc/$main/status"
if test -f operation.id; then
    /usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent observe-native-nm-fence "$(cat operation.id)"
fi
python3 -B - <<'PY'
from pathlib import Path
source = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(source, "commissioning socket", "exec"))
if Path("operation.id").is_file():
    operation = Path("operation.id").read_text().strip()
    result = call("network.nm.writer.execute", {"handoverOperationId": operation, "command": {"action": "status"}})
    print("Delegated broker after fence and before lease", result)
    assert result == {"error": "UNSUPPORTED"}
assert call("remote.status")["result"]["enabled"] is False
PY
/usr/bin/yofc-management-agent inspect-native-nm-writer-maintenance
root=/var/lib/kura-management-nm-writer
if test -f operation.id; then
    op=$(cat operation.id)
    for path in "$root/nm-ownership/transaction.json" "$root/firewall/imported-confirmed.json"; do
        if test -f "$path"; then
            stat -c '%u:%g:%a %d:%i %n' "$path"
            sha256sum "$path"
        fi
    done
    find "$root/nm-ownership" -maxdepth 1 -name '*.lease.json' -print -quit | cmp - /dev/null
    test -e /etc/kura/network-owner-agent && test -e /etc/kura/firewall-owner-agent
fi
