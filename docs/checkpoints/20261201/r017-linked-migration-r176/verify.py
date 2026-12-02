import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def phase_record(name, filename):
    return next(line for line in read(filename).splitlines() if line.endswith(name))


operation = json.loads(read("browser-stopped.json"))["operationId"]
assert json.loads(read("browser-activated.json"))["operationId"] == operation
observed, original = (json.loads(line) for line in read("final-original.log").splitlines())
assert observed["operationId"] == original["operationId"] == operation
assert observed["state"] == "ACTIVATED" and observed["currentStopped"] is False
stop = original["stopIntent"]
start = original["activationIntent"]
assert stop["scope"]["root"] == [240, 12098792]
assert stop["scope"]["bootId"] == start["bootId"]
assert stop["scope"]["initializationId"] == observed["initializationId"]
assert len(stop["units"]) == 4 and stop["units"] == start["units"]
assert original["stopReceipt"] == {"intentSha256": digest(stop), "returnCode": 0}
assert start["stopReceiptSha256"] == digest(original["stopReceipt"])
assert original["activationReceipt"] == {"intentSha256": digest(start), "returnCode": 0}

before = "stopped.txt"
after = "configured.txt"
db = "/opt/eclipse/kura/data/r176-h2-evidence/storage.mv.db"
assert phase_record(db, before) == phase_record(db, after)
for filename in (before, after):
    assert "Root 240:12098792" in read(filename)
    assert '"state": "STOPPED"' in read(filename)
    assert '"currentStopped": true' in read(filename)
    assert "UnitFileState=disabled" in read(filename)
    assert "Remote switch OFF" in read(filename)

values = dict(line.split("=", 1) for line in read("storage-after.log").splitlines())
seed = dict(line.split("=", 1) for line in read("linked-and-seed.log").splitlines() if line.startswith("main="))
assert seed["main"] != values["main"]
assert "Java Main " + values["main"] + " lease " in read("native-main.log")
assert values["provider"] == "org.eclipse.kura.db.h2db.provider"
for key in ("url", "operation", "receipt", "rows", "measured"):
    assert key + "=" + values[key] in read("linked-and-seed.log")
assert values["receipt"] == "CORE_COMMITTED"
assert (values["rows"], values["measured"]) == ("1", "17621")
assert "migration-command-exit=1" in read("active-migration-refusal.log")
assert "UnitFileState=disabled" in read("linked-migration-cohort.log")
assert "Recovery HTTPS 200" in read("native-main.log")
assert sum(line.startswith("PAYLOAD\t") for line in read("installed-payload.log").splitlines()) == 273
assert "Provides: kura-core-osgi-api2" in read("package-api2.log")
assert "Ran 15 tests" in read("core-layout-tests.log")
assert "Ran 7 tests" in read("cockpit-maintenance-linux.log")

exits = dict(line.split("\t") for line in read("exit-codes.tsv").splitlines())
for phase in (
    "linked-and-seed", "active-migration-refusal", "browser-linked-stop-retry", "linked-migration-cohort",
    "browser-vendor-start-current", "browser-stop-review-wait", "unpack", "configure", "browser-activate",
    "native-main", "final-original", "storage-after", "installed-payload", "package-api2", "cleanup", "park",
):
    assert exits[phase] == "0", phase
assert exits["install"] == "100" and exits["linked-migration"] == "1"
assert "final-original\t1\nfinal-original\t0" in read("exit-codes.tsv")
assert read("id").strip() + " exited 0" in read("parked")
assert len(read("source-inventory.tsv").splitlines()) == 18
print("R176: linked-runtime gate, reviewed migration, original R017 receipts, H2 row and 273 installed files")
