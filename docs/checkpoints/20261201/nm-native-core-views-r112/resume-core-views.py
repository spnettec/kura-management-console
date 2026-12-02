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
operation = Path("operation.id").read_text().strip()
assert operation == "23db1bea-87dd-4ea1-a3b7-2d5249f16887"
pic = json.loads(Path("prepare.raw").read_text())["result"]
assert pic["state"] == "PREPARED" and pic["operationId"] == operation
proof = json.loads(Path("review.raw").read_text())["result"]["preparationSource"]
root_group = ["/usr/sbin/runuser", "--user", "root", "--group", "kura-management", "--"]

def current():
    value = json.loads(subprocess.check_output([*root_group, program, "observe-native-nm-fence", operation], text=True))
    assert value["operationId"] == operation
    return value

def identity(path):
    return (path.stat().st_ino, hashlib.sha256(path.read_bytes()).hexdigest())

confirmed = current()
assert confirmed["state"]=="FENCED" and confirmed["markerPairVerified"]
plan = confirmed["planSha256"]
assert plan == "b8df290d127024d8d6dca8dad8c68d9adb114dcc5387634113aa098bdf3a2e6f"
state = root / "nm-ownership"
journal = state / "transaction.json"
journal_fields = json.loads(journal.read_text())
assert journal_fields.get("native") is None and journal_fields.get("initialization") is None
assert not Path("nativeApply.raw").exists()
arm_file = state / f"{operation}.root-fence-arm.json"
dispatch_file = state / f"{operation}.root-fence-dispatch.json"
assert arm_file.read_bytes() == dispatch_file.read_bytes()
template = {item: identity(item) for item in (root / "nm-template").iterdir() if item.is_file()}
final = {item: identity(item) for item in (journal, arm_file, dispatch_file, *markers)}
print("Continuing only the original FENCED operation with no native intent; no prepare, export, fence or test-bundle install repeat", flush=True)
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
subprocess.run(["/usr/bin/python3", "-B", "invoke-core-probe.py", "before", "227"], check=True)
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
