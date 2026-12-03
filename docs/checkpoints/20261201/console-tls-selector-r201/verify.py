from hashlib import sha256
import json
from pathlib import Path
import ssl


root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


def load(name):
    return json.loads(read(name))


def stamps(phase):
    rows = read(f"{phase}-stamps.tsv").splitlines()
    return rows[0], dict(row.split("\t", 1) for row in rows[1:])


verified = load("verified.json")
operation_id = verified["operation"]
old_selector = load("original-selector.json")
replacement = load("recreated-selector.json")
rollback = load("browser-rollback.json")
assert old_selector["id"] == operation_id and old_selector["tls"] is not None
assert replacement["id"] == rollback["generatedReplacementSelector"] != operation_id
assert replacement["tls"] is None
assert rollback["operation"] == operation_id
assert rollback["state"] == "APPLIED" and not rollback["observedActive"]
assert rollback["healthy"] and rollback["peers"] == verified["before"] and rollback["writes"] == []
assert load("old-maintenance-check.txt") == {"ok": True}
setup = load("browser-recovered-setup.json")
database = read("baseline-db.txt").splitlines()
assert len(database) == 3
assert database[0] == setup["installationId"] + "|" + verified["initialization"]["operationId"]
assert database[1] == "r201-installer-admin|r201-tenant|admin"
assert database[2].isdigit()
release = load("formal-image-receipt.json")["image"]
assert release["architecture"] == "arm64"
assert release["imageId"] == read("fix-image-id.txt").strip()
assert release["sourceRevision"] == read("fix-revision.txt").strip()
assert release["archiveSha256"] == read("formal-artifact-sha256.txt").split()[0]
actual_elf = next(line.split()[0] for line in read("fixed-runtime.txt").splitlines()
                  if line.endswith("/usr/local/bin/yofc-management-console"))
assert release["binarySha256"] == actual_elf
assert read("fixed-runtime.txt").splitlines()[3:] == read("runtime.txt").splitlines()[3:]

selector_name = "tls-runtime-active.json"
initial_root, initial_files = stamps("baseline")
assert initial_root == read("root-baseline.txt").split()[0]
assert f"tls-operations/{operation_id}.intent.json" in initial_files
assert f"tls-operations/{operation_id}.receipt.json" in initial_files
assert initial_files[selector_name].split()[-1] == sha256((root / "original-selector.json").read_bytes()).hexdigest()
unchanged = {path: value for path, value in initial_files.items() if path != selector_name}
rollback_root, rollback_files = stamps("old-rollback")
replaced = rollback_files.pop(selector_name)
assert replaced.split()[-1] == sha256((root / "recreated-selector.json").read_bytes()).hexdigest()
assert replaced != initial_files[selector_name]
assert (rollback_root, rollback_files) == (initial_root, unchanged)
assert stamps("fixed-fault") == (initial_root, unchanged)
for phase in ("old-restored", "fixed-before", "fixed-restored"):
    assert stamps(phase) == (initial_root, initial_files)
for phase in ("old-restored", "fixed-fault", "fixed-restored"):
    assert read(f"{phase}-db.txt") == read("baseline-db.txt")

fixed, image, before, before_pid = read("fixed-before-process.tsv").split()
assert image == read("fix-image-id.txt").strip()
recorded_image, platform, revision = read("formal-image.tsv").split()
assert (recorded_image, platform, revision) == (image, "linux/arm64", read("fix-revision.txt").strip())
assert read("fixed-fault-state.tsv").split() == [fixed, "exited", "1", "0", "false"]
restored, restored_image, after, after_pid = read("fixed-restored-process.tsv").split()
assert (fixed, image) == (restored, restored_image) and before != after
assert int(before_pid) > 0 and int(after_pid) > 0
for fixture in ("fixed-fault-native.log", "fixed-fault-maintenance.log"):
    assert "active TLS selector missing after activation was recorded" in read(fixture)
assert read("fixed-baseline-ready.json") == read("fixed-restored-ready.json")
for phase in ("fixed-baseline", "fixed-restored"):
    assert load(f"{phase}-maintenance.txt") == {"ok": True}

cold = load("browser-cold.json")
peer = sha256(ssl.PEM_cert_to_DER_cert(read("successor-public.pem"))).hexdigest()
assert cold["after"] == verified["after"] == [peer, peer]
assert cold["operation"] == cold["activeGeneration"] == operation_id
assert cold["state"] == "APPLIED" and cold["observedActive"] and cold["blockingOperationId"] is None
assert cold["originalCsr"] == verified["csr"] and cold["csrState"] == "STAGED"
assert cold["uploadOperation"] == verified["importOperation"] and cold["uploadState"] == "APPLIED"
assert cold["initialization"] == verified["initialization"]["operationId"] and cold["initializationState"] == "APPLIED"
assert cold["writes"] == []

assert read("protected-before.txt") == read("protected-after.txt")
for inventory in ("orb-running.tsv", "docker-running.txt", "parallels-running.txt"):
    assert read(f"before-{inventory}") == read(f"after-{inventory}")
parked = read("parked.tsv").splitlines()
assert len(parked) == 3 and all(row.split()[1:] == ["exited", "0", "false"] for row in parked)
codes = dict(row.split("\t") for row in read("exit-codes.tsv").splitlines())
assert codes["regression-before-fix"] == "101" and codes["fix-commit-console-unit-regression"] == "0"
assert codes["fixed-formal-image-refuses-selector-loss"] == codes["fixed-read-only-maintenance-refuses-selector-loss"] == "1"
assert codes["fixed-loopback-https-unavailable"] != "0"
assert codes["fixed-same-root-browser-and-tls-peers"] == codes["r201-containers-parked-and-r21-r190-unchanged"] == "0"
print("R201 rollback, fixed startup/maintenance, original inode, browser and database evidence passed")
