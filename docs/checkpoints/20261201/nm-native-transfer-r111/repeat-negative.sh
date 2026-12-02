#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r111
test "$(hostname)" = yofc-nm-native-transfer-r111-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = c67f9cb6-337c-4430-bbbe-f833ad45a359
python3 -B - <<'PY'
from pathlib import Path
import hashlib
import json
source = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(source, "commissioning socket", "exec"))
operation = Path("operation.id").read_text().strip()
assert operation=="5d99a1da-a3fd-4ddb-83e2-3e82068d8e31"
root = Path("/var/lib/kura-management-nm-writer")
phase = json.loads(Path("initializationOriginal.raw").read_text())["result"]
assert phase["state"]=="FENCED" and phase["nativeTransfer"]["state"]=="APPLIED"
assert phase["initialization"]["state"]=="COMMITTED"
token=json.loads(Path("prepare.raw").read_text())["result"]["confirmationToken"]
items=[root/"nm-ownership/transaction.json",root/"firewall/imported-confirmed.json"] + [
   Path("/etc/kura")/name for name in ("network-owner-agent","firewall-owner-agent")]
def evidence():
    return [(p.stat().st_ino,hashlib.sha256(p.read_bytes()).hexdigest()) for p in items]
original=evidence()
method="network.nm.writer.handover"
for action in ("nativeApply","initialize"):
    repeated=call(method,{"action":action,"operationId":operation,"confirmationToken":token})
    assert repeated=={"error":"OUTCOME_UNKNOWN"}, repeated
    print(action,"repeated request refused at admission",repeated["error"],flush=True)
assert original==evidence()
assert call(method,{"action":"nativeOriginal","operationId":operation})=={"result":phase}
print("Journal, both fences and confirmed policy retain original inode and SHA-256")
PY
