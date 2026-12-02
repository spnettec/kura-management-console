#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-startup-r116-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = 67aa983f-9686-4df3-8824-a2e571b3a426
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884735
cd /srv/yofc-r116
test "$(cat operation.id)" = 6dbbe339-b320-46b9-9d92-8b30a1d98325
core=$(systemctl show -P MainPID kura.service)
test "$core" = 1570
systemctl is-active kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket
test -S /run/kura-management-agent-runtime/control.sock
test "$(systemctl show -P MainPID kura.service)" = "$core"
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
test "$agent" -gt 1
test "$(readlink /proc/"$agent"/exe)" = /usr/bin/yofc-management-agent
awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
python3 -B - "$core" <<'PY'
import json,sys
from time import sleep
from pathlib import Path
source=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source,'typed writer helpers','exec'))
for i in range(24):
    v=local("agent.status", None).get("result",{})
    if v.get("agentAvailable") and v.get("kuraAvailable"):
        break
    sleep(2)
assert v.get("agentAvailable") and v.get("kuraAvailable"),v
print('Agent and new Core have an actual registration',bool(v["kuraAvailable"]),flush=True)
off=local("remote.status",None)["result"]
assert off["enabled"] is False
print('Remote OFF',flush=True)
owner=local("network.nm.writer.startup.observe", {"mainPid":int(sys.argv[1]),"query":{"kind":"owner"}})
print("Live owner",owner.get("error") or "AVAILABLE",flush=True)
review=local("network.nm.writer.review", {"handoverOperationId":HANDOVER})
print("Broker review",review.get("error") or review.get("result",{}).get("ownership"),flush=True)
source=local("network.nm.writer.execute", {"handoverOperationId":HANDOVER,"command":{"action":"source"}})
print("Broker source",source.get("error") or "AVAILABLE",flush=True)
status=local("network.nm.writer.execute", {"handoverOperationId":HANDOVER,"command":{"action":"status"}})
print("Broker status",status.get("error") or status.get("result",{}).get("state"),flush=True)
primary_unchanged()
PY
test ! -e /var/lib/kura-management-nm-writer/nm/transaction.json
test "$(sha256sum "/var/lib/kura-management-nm-writer/nm-ownership/$(cat operation.id).lease.json" | awk '{print $1}')" = e610bdf1ae4cdc3e3877aece9a797f81f1939617122f1154beb56b9385d8abf3
