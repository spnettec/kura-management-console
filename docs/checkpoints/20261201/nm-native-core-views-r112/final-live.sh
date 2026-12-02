#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r112
test "$(hostname)" = yofc-nm-native-core-views-r112-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = 351c7b17-7f88-4310-9b9d-cd5d989a221d
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
systemctl is-active kura.service kura-management-agent-v2.service NetworkManager.service kura-management-nm-writer.socket
test "$(systemctl is-enabled firewall.service || :)" = disabled
test ! -e /var/lib/kura-management-agent/nm-ownership
test "$(busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints)" = 'ao 0'
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
printf 'Original primary route matches; NetworkManager checkpoints 0\n'
test "$(nmcli -g GENERAL.CONNECTION device show "$(cat secondary)")" = r112-paired-source
printf 'Active secondary profile '; nmcli -g connection.uuid connection show r112-paired-source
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
test -s core-views-before.json && test -s core-views-after.json
python3 -B - <<'PY'
import json
from pathlib import Path
op=Path("operation.id").read_text().strip()
before=json.loads(Path("core-views-before.json").read_text())
after=json.loads(Path("core-views-after.json").read_text())
assert before["state"]=="UNINITIALIZED_REFUSED"
assert after["state"]=="CONFIRMED_VIEWS_READ" and after["operationId"]==op
assert before["mainPid"]==after["mainPid"] and not after["writeEnabled"]
print("Same legal Kura Main refused uninitialized reads and verified both confirmed views")
PY
cmp native-core-views.jar /opt/eclipse/kura/data/r112-bundle/native-core-views.jar
rm -- /opt/eclipse/kura/data/r112-bundle/native-core-views.jar
rmdir -- /opt/eclipse/kura/data/r112-bundle
