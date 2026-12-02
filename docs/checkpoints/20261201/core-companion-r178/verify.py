import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


def records(name):
    return [json.loads(line) for line in read(name).splitlines() if line.startswith("{")]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


op = json.loads(read("browser-stopped.json"))["operationId"]
assert json.loads(read("browser-activated.json"))["operationId"] == op
observed, original = records("final-r017.log")
stop = original["stopIntent"]
start = original["activationIntent"]
assert observed["operationId"] == original["operationId"] == op
assert observed["state"] == "ACTIVATED" and observed["currentStopped"] is False
assert stop["scope"]["root"] == [240, 12142620]
assert stop["scope"]["bootId"] == start["bootId"]
assert stop["scope"]["initializationId"] == observed["initializationId"]
assert len(stop["units"]) == 4 and stop["units"] == start["units"]
assert original["stopReceipt"] == {"intentSha256": digest(stop), "returnCode": 0}
assert start["stopReceiptSha256"] == digest(original["stopReceipt"])
assert original["activationReceipt"] == {"intentSha256": digest(start), "returnCode": 0}

prepared = records("companion-prepare.log")[-1]
incomplete = records("companion-incomplete.log")[-1]
complete = records("companion-complete.log")
assert prepared["state"] == incomplete["state"] == "UNKNOWN"
assert prepared["requestId"] == incomplete["requestId"] == complete[0]["requestId"]
assert complete[0]["state"] == complete[1]["state"] == "APPLIED"
assert all(item["unitStarted"] is False and item["replayed"] is False for item in complete[:5])
assert len({item["requestId"] for item in complete[2:5]}) == 3
for grant in complete[2:5]:
    assert grant["state"] == "APPLIED" and grant["currentReadiness"] == "READY"
    assert grant["remoteEnabled"] is False
assert complete[-2]["operationId"] == op and complete[-2]["currentStopped"] is True
assert complete[-1]["originalPeerId"] == complete[2]["requestId"]
assert complete[-1]["otherPeerFieldsExact"] is True
assert complete[-1]["oldCoreUnitSha256"] != complete[-1]["newCoreUnitSha256"]
assert "premature_complete_exit=1" in read("companion-incomplete.log")
assert "iU  kura-core" in read("companion-core.log")

db = "/opt/eclipse/kura/data/r178-h2-evidence/storage.mv.db"
before, after = [next(line for line in read(name).splitlines() if line.endswith(db))
                 for name in ("stopped.txt", "configured.txt")]
assert before == after
seed, restored = [dict(line.split("=", 1) for line in read(name).splitlines())
                  for name in ("h2-seed.log", "h2-read.log")]
assert seed.pop("main") != restored.pop("main")
assert seed == restored
assert restored["measured"] == "17821" and restored["rows"] == "1"
assert restored["receipt"] == "CORE_COMMITTED"
local = json.loads(read("final-local-peer.log"))
assert local["agentAvailable"] and local["kuraAvailable"]
assert "CacheDirectoryMode=0700" in read("runtime-scope.log")
assert "Remote switch OFF" in read("runtime-scope.log")
assert "Recovery HTTPS 200" in read("final-main.log")
assert "Ran 11 tests" in read("build-and-test.log") and "Ran 25 tests" in read("build-and-test.log")
assert sum(line.startswith("PAYLOAD\t") for line in read("installed-payload.log").splitlines()) == 273
exits = dict(line.split("\t") for line in read("exit-codes.tsv").splitlines())
for phase in ("companion-prepare", "companion-core", "companion-incomplete", "companion-networking",
              "companion-complete", "browser-activate-original", "final-r017", "h2-read",
              "final-local-peer", "installed-payload", "cleanup-guest", "park"):
    assert exits[phase] == "0", phase
assert read("id").strip() + " exited 0" in read("parked")
print("R178: original companion and R017 receipts, three grants, H2 row, and 273 installed files")
