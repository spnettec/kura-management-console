#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-firewall-source-r109-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = 3b860ffd-b7df-4f7a-9806-7181ea67d3cb
cd /srv/yofc-r109/r109
python3 -B - <<'PY'
from pathlib import Path
import hashlib
import json

operation = Path("operation.id").read_text().strip()
assert operation=="733f0dd0-8665-47e4-925b-7ba535f5175a"
prepare = json.loads(Path("prepare.raw").read_text())["result"]
original = json.loads(Path("original.raw").read_text())["result"]
assert original["schemaVersion"]==1
assert prepare == {k:v for k,v in original.items() if k!="schemaVersion"}
assert original["operationId"]==operation and original["state"]=="PREPARED"
assert len(prepare["confirmationToken"])==32
assert prepare["sourceDigest"]==json.loads(Path("review.raw").read_text())["result"]["preparationSource"]["sourceDigest"]
print("Prepared and original operation, state, source digest, revision and protected token match; original also carries schemaVersion 1")
root=Path("/var/lib/kura-management-nm-writer")
def inventory():
    return {path.relative_to(root):(path.stat().st_ino,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
            for branch in ("nm-template","nm-ownership") for path in (root/branch).rglob("*") if path.is_file()}
before=inventory()
read = Path("../commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(read,"commissioning socket","exec"))
fresh=call("network.nm.writer.handover",{"action":"original","operationId":operation})["result"]
assert fresh == original
assert before == inventory()
print("Fresh original",{"operationId":fresh["operationId"],"state":fresh["state"],"originalInodesAndDigestsPreserved":True})
assert any(path.suffix==".cipher" for path in before)
for path,(_,size,digest) in sorted(before.items()):
    print(path,size,digest)
    if path.suffix==".json":
        value=json.loads((root/path).read_text())
        print({k:value[k] for k in ("schemaVersion","operationId","phase","state") if k in value})
template=json.loads((root/"nm-template/transaction.json").read_text())
ownership=json.loads((root/"nm-ownership/transaction.json").read_text())
assert template["phase"].lower()=="ready" and template["operationId"]==operation
assert ownership["state"].lower()=="prepared" and ownership["operationId"]==operation
PY
