from hashlib import sha256
import json
from pathlib import Path
import ssl


root = Path(__file__).parent


def read(name):
    return (root / name).read_text()


def load(name):
    return json.loads(read(name))


def stamps(phase):
    lines = read(f"{phase}-stamps.tsv").splitlines()
    return lines[0], dict(line.split("\t", 1) for line in lines[1:])


verified = load("verified.json")
operation = verified["operation"]
receipt = f"tls-operations/{operation}.receipt.json"
original = load("original-activation-receipt.json")
wrong = load("nonmatching-activation-receipt.json")
assert original["operationId"] == operation
assert original == {**wrong, "expectedGeneration": original["expectedGeneration"]}
assert wrong["expectedGeneration"] != original["expectedGeneration"]
assert load("active-selector.json")["id"] == operation
peer = sha256(ssl.PEM_cert_to_DER_cert(read("successor-public.pem"))).hexdigest()
assert verified["after"] == [peer, peer]
assert verified["before"][0] != peer
baseline_root, baseline_files = stamps("before")
assert baseline_root == read("root-baseline.txt").strip()
assert baseline_files[receipt].split()[-1] == sha256((root / "original-activation-receipt.json").read_bytes()).hexdigest()
for name in ("missing", "mismatch"):
    fault = load(f"browser-{name}.json")
    assert fault["fault"] == name and fault["cleanBrowserStorage"]
    assert fault["originalOperation"] == fault["activeGeneration"] == fault["blockingOperationId"] == operation
    assert fault["state"] == "UNKNOWN" and fault["observedActive"] and fault["healthy"]
    assert fault["activationDisabled"] and fault["acknowledgmentAbsent"]
    assert fault["peers"] == [peer, peer]
    fault_root, fault_files = stamps(name)
    assert fault_root == baseline_root
    if name == "missing":
        assert receipt not in fault_files
    else:
        assert fault_files.pop(receipt).split()[-1] == sha256((root / "nonmatching-activation-receipt.json").read_bytes()).hexdigest()
    assert fault_files == {path: value for path, value in baseline_files.items() if path != receipt}
cold = load("browser-cold.json")
assert cold["operation"] == cold["activeGeneration"] == operation
assert cold["state"] == "APPLIED" and cold["observedActive"] and cold["blockingOperationId"] is None
assert cold["after"] == [peer, peer]
for name in ("missing", "mismatch", "cold"):
    browser = load(f"browser-{name}.json")
    assert browser["writes"] == []
    assert browser["originalCsr"] == verified["csr"] and browser["csrState"] == "STAGED"
    assert browser["uploadOperation"] == verified["importOperation"] and browser["uploadState"] == "APPLIED"
    assert browser["initialization"] == verified["initialization"]["operationId"] and browser["initializationState"] == "APPLIED"
assert stamps("restored-before-start") == stamps("restored-after-start") == (baseline_root, baseline_files)
processes = [read(f"{phase}-process.tsv").split() for phase in ("before", "missing", "mismatch", "restored")]
assert len({row[0] for row in processes}) == 1 and len({row[1] for row in processes}) == 4
for phase in ("missing", "mismatch", "restored"):
    assert read(f"{phase}-db.txt") == read("before-db.txt")
    assert load(f"{phase}-ready.json") == load("before-ready.json")
for subject in ("protected", "orb-running", "docker-running", "parallels-running"):
    if subject == "protected":
        assert read("protected-before.txt") == read("protected-after.txt")
    else:
        ext = "tsv" if subject == "orb-running" else "txt"
        assert read(f"before-{subject}.{ext}") == read(f"after-{subject}.{ext}")
assert read("r190-root-readback.txt").splitlines() == [read("protected-after.txt").splitlines()[0], "root=246:12555351"]
assert all(line.split()[1:] == ["exited", "0", "false"] for line in read("parked.tsv").splitlines())
codes = dict(line.split("\t") for line in read("exit-codes.tsv").splitlines())
assert {name for name, value in codes.items() if value != "0"} == {
    "missing-native-maintenance", "mismatch-native-maintenance",
}
assert codes["missing-native-maintenance"] == codes["mismatch-native-maintenance"] == "1"
print("R200 original operation, TLS peers, file evidence, DB continuity and scene checks passed")
