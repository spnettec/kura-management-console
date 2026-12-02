import hashlib
import json
import subprocess
import uuid
from pathlib import Path

socket_code = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(socket_code, "commissioning socket", "exec"))

program = "/usr/bin/yofc-management-agent"
method = "network.nm.writer.handover"
root = Path("/var/lib/kura-management-nm-writer")
markers = [Path("/etc/kura") / name for name in ("network-owner-agent", "firewall-owner-agent")]
assert not any(path.exists() for path in markers)
operation = Path("operation.id").read_text().strip()
assert operation == "7b8213f2-5fec-4e2d-bf59-7e7c305fa523"
pic = json.loads(Path("prepare.raw").read_text())["result"]
snapshot = json.loads(Path("original.raw").read_text())
assert snapshot == {"result": {"schemaVersion": 1, **pic}}
assert pic["operationId"] == operation and pic["state"] == "PREPARED"
root_group = ["/usr/sbin/runuser", "--user", "root", "--group", "kura-management", "--"]
print("Continuing only the original PREPARED operation; no new prepare or export", flush=True)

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
