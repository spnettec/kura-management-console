import json
from pathlib import Path
from time import sleep
import uuid

source = Path("../commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(source, "commissioning socket", "exec"))
method = "network.nm.writer.handover"
root = Path("/var/lib/kura-management-nm-writer")
assert not (root / "nm-template").exists()
assert not (root / "nm-ownership").exists()
assert call("agent.status")["result"]["kuraAvailable"] is True
assert call("remote.status")["result"]["enabled"] is False
assert call("network.nm.inspect")["result"]["backend"] == "NetworkManager"
review = call(method, {"action": "review"})
for attempt in range(6):
    if review.get("error") != "KURA_UNAVAILABLE":
        break
    sleep(2)
    review = call(method, {"action": "review"})
Path("review.raw").write_text(json.dumps(review, sort_keys=True) + "\n")
if "result" not in review:
    print(json.dumps({"reviewError": review.get("error"), "templateAbsent": not (root / "nm-template").exists()}), flush=True)
    raise SystemExit(2)
proof = review["result"]["preparationSource"]
digest = proof["sourceDigest"]
native = proof["nativeSource"]
assert len(digest) == 64 and review["result"]["state"] == "UNMANAGED"
assert native["sourceKind"] == "legacy.native.source.v1" and native["selectedRuleCount"] > 0
print(json.dumps({
    "reviewState": review["result"]["state"],
    "sourceDigest": digest,
    "writerModelSha256": native["writerModelSha256"],
    "classificationDigest": native["classificationDigest"],
    "originalChains": native["originalChains"],
    "selectedRuleCount": native["selectedRuleCount"],
}, sort_keys=True), flush=True)
operation = str(uuid.uuid4())
with Path("operation.id").open("x") as stream:
    stream.write(operation + "\n")
print("Operation", operation, flush=True)
stale = call(method, {"action": "prepare", "operationId": operation, "sourceDigest": "0" * 64})
assert stale == {"error": "CONFLICT"} and not (root / "nm-template").exists(), stale
print("Stale digest rejected before export intent", flush=True)
prepared = call(method, {"action": "prepare", "operationId": operation, "sourceDigest": digest})
Path("prepare.raw").write_text(json.dumps(prepared, sort_keys=True) + "\n")
original = call(method, {"action": "original", "operationId": operation})
Path("original.raw").write_text(json.dumps(original, sort_keys=True) + "\n")
print(json.dumps({
    "operationId": operation,
    "prepareState": prepared.get("result", {}).get("state"),
    "prepareError": prepared.get("error"),
    "originalState": original.get("result", {}).get("state"),
    "originalError": original.get("error"),
}, sort_keys=True), flush=True)
if original.get("result", {}).get("state") != "PREPARED":
    raise SystemExit(3)
assert prepared["result"] == original["result"]
