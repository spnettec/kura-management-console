import hashlib
import json
import subprocess
from time import sleep
import uuid
from pathlib import Path

socket_code = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(socket_code, "commissioning socket", "exec"))

program = "/usr/bin/yofc-management-agent"
method = "network.nm.writer.handover"
root = Path("/var/lib/kura-management-nm-writer")
markers = [Path("/etc/kura") / name for name in ("network-owner-agent", "firewall-owner-agent")]
assert not any(path.exists() for path in markers)
assert call("agent.status")["result"]["kuraAvailable"] is True
assert call("remote.status")["result"]["enabled"] is False
review = call(method, {"action": "review"})
for _ in range(12):
    if review.get("error") not in ("INTERNAL", "KURA_UNAVAILABLE", "NOT_FOUND"):
        break
    print("Read-only provider readiness", review.get("error"), flush=True)
    sleep(2)
    review = call(method, {"action": "review"})
Path("review.raw").write_text(json.dumps(review) + "\n")
assert review.get("result", {}).get("state") == "UNMANAGED", review.get("error")
proof = review["result"]["preparationSource"]
digest = proof["sourceDigest"]
native = proof["nativeSource"]
assert native["sourceKind"] == "legacy.native.source.v1" and native["selectedRuleCount"] > 0
print(json.dumps({"sourceDigest": digest, "selectedRuleCount": native["selectedRuleCount"],
    "originalChains": native["originalChains"], "writerModelSha256": native["writerModelSha256"]}), flush=True)
operation = str(uuid.uuid4())
with Path("operation.id").open("x") as stream:
    stream.write(operation + "\n")
print("Operation", operation, flush=True)
stale = call(method, {"action": "prepare", "operationId": operation, "sourceDigest": "0" * 64})
assert stale == {"error": "CONFLICT"} and not (root / "nm-template").exists(), stale
prepared = call(method, {"action": "prepare", "operationId": operation, "sourceDigest": digest})
Path("prepare.raw").write_text(json.dumps(prepared) + "\n")
assert prepared.get("result", {}).get("state") == "PREPARED", prepared.get("error")
pic = prepared["result"]
snapshot = call(method, {"action": "original", "operationId": operation})
Path("original.raw").write_text(json.dumps(snapshot) + "\n")
assert snapshot == {"result": {"schemaVersion": 1, **pic}}
print("Once-only export prepared and original readback matched", flush=True)

root_group = ["/usr/sbin/runuser", "--user", "root", "--group", "kura-management", "--"]

def current():
    result = json.loads(subprocess.check_output([*root_group, program, "observe-native-nm-fence", operation], text=True))
    assert result["operationId"] == operation
    return result

def checked_refusal(command, expected):
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode != 0 and expected in result.stderr, (result.returncode, result.stderr[:300])
    print("Publisher refusal:", expected, "exit", result.returncode, flush=True)

def identity(path):
    return (path.stat().st_ino, hashlib.sha256(path.read_bytes()).hexdigest())

initial = current()
assert initial["state"] == "PREPARED" and initial["markerPairVerified"] is False
plan = initial["planSha256"]
print("Before markers", initial, flush=True)
template = {item: identity(item) for item in (root / "nm-template").iterdir() if item.is_file()}
assert any(path.suffix == ".cipher" for path in template)
journal = root / "nm-ownership" / "transaction.json"
original_journal = identity(journal)
before_fence = call(method, {"action": "nativeApply", "operationId": operation,
    "confirmationToken": pic["confirmationToken"]})
assert before_fence == {"error":"CONFLICT"}, before_fence
assert identity(journal) == original_journal and not any(path.exists() for path in markers)
print("Actual Java drain refused before both fences; no native intent", flush=True)
checked_refusal(["/usr/sbin/runuser", "-u", "kura-management-agent", "--", program,
                 "publish-native-nm-fence", operation], "FORBIDDEN: installed Root publisher required")
other = str(uuid.uuid4())
checked_refusal([*root_group, program, "publish-native-nm-fence", other], "FORBIDDEN: original local Root operation required")
kura_pid = int(subprocess.check_output(["systemctl", "show", "-P", "MainPID", "kura.service"]))
arm = {"action": "armFence", "operationId": operation,
       "confirmationToken": pic["confirmationToken"], "kuraPid": kura_pid}
wrong_peer = call(method, {**arm, "kuraPid": kura_pid + 1})
assert wrong_peer == {"error": "CONFLICT"}, wrong_peer
bad_token = "0" * 32
assert bad_token != pic["confirmationToken"]
wrong_token = call(method, {**arm, "confirmationToken": bad_token})
assert wrong_token == {"error": "FORBIDDEN"}, wrong_token
assert current() == initial and original_journal == identity(journal)
assert not any(path.exists() for path in markers)
assert not list((root / "nm-ownership").glob("*.root-fence-*.json"))
print("Current registration and token refusals left original PREPARED and no markers or arm", flush=True)
result = subprocess.run([*root_group, program, "publish-native-nm-fence", operation], capture_output=True, text=True, check=False)
Path("publish.raw").write_text(result.stdout + result.stderr)
print("Single publisher dispatch exit", result.returncode, flush=True)
if result.returncode != 0:
    print(result.stderr.strip(), flush=True)
    print("Observed after failure", current(), flush=True)
    raise SystemExit(4)
published = json.loads(result.stdout)
assert published == {"operationId": operation, "state": "FENCED"}, published
observed = current()
assert observed == {**initial, "state": "FENCED", "markerPairVerified": True}
print("Published and read back", observed, flush=True)
state = root / "nm-ownership"
arm_file = state / f"{operation}.root-fence-arm.json"
dispatch_file = state / f"{operation}.root-fence-dispatch.json"
assert arm_file.read_bytes() == dispatch_file.read_bytes()
final = {item: identity(item) for item in (journal, arm_file, dispatch_file, *markers)}
assert len({final[path][0] for path in markers}) == 2
for marker in markers:
    marker_json = json.loads(marker.read_text())
    assert marker_json["operationId"] == operation and marker_json["planSha256"] == plan
for path, (inode, digest) in sorted(final.items()):
    print(path, "inode", inode, "sha256", digest, flush=True)
assert {item: identity(item) for item in template} == template
checked_refusal([*root_group, program, "publish-native-nm-fence", operation], "OUTCOME_UNKNOWN: query the original fence")
assert current() == observed and {item: identity(item) for item in final} == final
assert not (state / f"{operation}.lease.json").exists()
print("Template unchanged; repeat rejected at admission; original marker and journal bytes unchanged", flush=True)

policy = root / "firewall/imported-confirmed.json"
def ownership_action(action, needs_token=False):
    params = {"action": action, "operationId": operation}
    if needs_token:
        params["confirmationToken"] = pic["confirmationToken"]
    result = call(method, params)
    with Path(f"{action}.raw").open("x") as stream:
        stream.write(json.dumps(result) + "\n")
    print(action, {k: result.get("result", {}).get(k)
        for k in ("state", "nativeTransfer", "initialization")
        if k in result.get("result", {})}, "error", result.get("error"), flush=True)
    return result

def physical_rules(label):
    raw = subprocess.check_output(["/usr/sbin/nft", "-j", "-a", "-p", "list", "ruleset"])
    Path(f"{label}.nft.raw").write_bytes(raw)
    model = json.loads(raw)
    rules = [entry["rule"] for entry in model["nftables"] if "rule" in entry]
    marker_rules = [entry for entry in rules if str(entry.get("comment", "")).startswith("yofc-t-")]
    return len(rules), len(marker_rules)

before = physical_rules("before-transfer")
blocked = call(method, {"action":"initialize", "operationId": operation,
    "confirmationToken": pic["confirmationToken"]})
print("Initialize without native outcome", blocked.get("error"), flush=True)
assert blocked == {"error":"OUTCOME_UNKNOWN"}, blocked
assert not policy.exists() and identity(journal) == final[journal]
for view in ("network.nm.template.confirmed", "network.nm.template.chunk", "firewall.kura.view"):
    assert call(view,{}) == {"error":"FORBIDDEN"}
print("Unregistered local Root cannot access the Core views", flush=True)
subprocess.run(["/usr/bin/python3", "-B", "invoke-core-probe.py", "before"], check=True)
raw_effect = ownership_action("nativeApply", True)
native = raw_effect.get("result", {}).get("nativeTransfer", {})
if native.get("state") != "APPLIED":
    print("Stopped at original native phase; no automatic repeat", current(), flush=True)
    raise SystemExit(5)
assert raw_effect["result"]["state"] == "FENCED"
assert native["epoch"]["bootId"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
after = physical_rules("after-transfer")
assert before[0] == after[0] and after[1] - before[1] == proof["nativeSource"]["selectedRuleCount"]
print("Live nft rules before/after and original replacement comments:", before, after, flush=True)
verified = ownership_action("nativeOriginal")
assert verified == raw_effect
initialized = ownership_action("initialize", True)
initialization = initialized.get("result", {}).get("initialization", {})
if initialization.get("state") != "COMMITTED":
    print("Stopped before policy acknowledgement; do not republish", current(), flush=True)
    raise SystemExit(6)
assert initialized["result"]["state"] == "FENCED"
assert initialization["operationId"] == operation and initialization["initializedRevision"] == 1
assert hashlib.sha256(policy.read_bytes()).hexdigest() == initialization["initializedPolicySha256"]
still = ownership_action("initializationOriginal")
assert still == initialized
assert {item: identity(item) for item in template} == template
assert {item: identity(item) for item in (*markers, arm_file, dispatch_file)} == {
    item: final[item] for item in (*markers, arm_file, dispatch_file)}
print("Confirmed policy, inode, SHA", identity(policy), flush=True)
assert not (state / f"{operation}.lease.json").exists()

immutable = [journal, policy, *template, *markers]
before_views = {item: identity(item) for item in immutable}
subprocess.run(["/usr/bin/python3", "-B", "invoke-core-probe.py", "after"], check=True)
views = json.loads(Path("core-views-after.json").read_text())
receipt = json.loads((root / f"nm-template/{operation}.receipt.json").read_text())
assert views["operationId"] == operation and views["planSha256"] == plan
assert views["templateSha256"] == receipt["templateSha256"]
assert views["firewallSourceDigest"] == initialization["initializedPolicySha256"]
assert views["layoutSha256"] == initialization["initializedLayoutSha256"]
assert {item: identity(item) for item in immutable} == before_views
print("The registered JVM's two confirmed views match installed template, policy and native layout receipts", flush=True)
