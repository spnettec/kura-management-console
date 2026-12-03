from hashlib import sha256
import json
from pathlib import Path
import ssl
import subprocess


root = Path(__file__).parent
faults = [
    "selector-invalid-json", "selector-dangling-link", "server-key-missing",
    "client-ca-missing", "server-cert-replaced",
]


def read(name):
    return (root / name).read_text()


def load(name):
    return json.loads(read(name))


def stamps(name):
    lines = read(name).splitlines()
    return lines[0], dict(line.split("\t", 1) for line in lines[1:])


verified = load("verified.json")
selector = load("original-selector.json")
operation = verified["operation"]
assert selector["id"] == operation
fingerprint = sha256(ssl.PEM_cert_to_DER_cert(read("successor-public.pem"))).hexdigest()
assert verified["after"] == [fingerprint, fingerprint]
assert load("recovered-original.json")["originalOperation"] == operation
assert load("recovered-original.json")["observedActive"]
assert load("recovered-original.json")["writes"] == []
image = load("formal-image-receipt.json")["image"]
lineage = dict(row.split("\t") for row in read("image-lineage.tsv").splitlines())
assert lineage["source"] == image["sourceRevision"]
assert lineage["image"] == image["imageId"]
actual_elf = next(row.split()[0] for row in read("runtime.txt").splitlines()
                  if row.endswith("/usr/local/bin/yofc-management-console"))
assert actual_elf == image["binarySha256"]

baseline_root, baseline_files = stamps("baseline-stamps.tsv")
assert baseline_root == read("root-baseline.txt").split()[0]
assert stamps("final-stamps.tsv") == (baseline_root, baseline_files)
setup = load("browser-recovered-setup.json")
setup_id = verified["initialization"]["operationId"]
assert read("baseline-db.txt").splitlines()[:2] == [
    setup["installationId"] + "|" + setup_id,
    "r202-installer-admin|r202-tenant|admin",
]
center_id = read("scene.tsv").split()[0]
for fault in faults:
    row = read(f"{fault}-quarantined.tsv").strip().split("\t")
    target, saved, inode, digest = row
    assert baseline_files[target].split("\t")[0].startswith(inode)
    assert baseline_files[target].split("\t")[1] == digest
    assert read(f"{fault}-restored.tsv").strip().split("\t") == [saved, target, inode, digest]
    injected_root, injected_files = stamps(f"{fault}-injected-stamps.tsv")
    assert injected_root == baseline_root
    assert {name: val for name, val in injected_files.items() if name != target} == {
        name: val for name, val in baseline_files.items() if name != target
    }
    if fault in ("server-key-missing", "client-ca-missing"):
        assert target not in injected_files
    else:
        assert injected_files[target] != baseline_files[target]
    assert stamps(f"{fault}-after-start-stamps.tsv") == (injected_root, injected_files)
    assert read(f"{fault}-state.tsv").split() == [center_id, "exited", "1", "0", "false"]
    assert stamps(f"{fault}-restored-stamps.tsv") == (baseline_root, baseline_files)
    assert read(f"{fault}-db.txt") == read(f"{fault}-restored-db.txt") == read("baseline-db.txt")
    assert load(f"{fault}-restored-ready.json") == load("baseline-ready.json")
    assert load(f"{fault}-restored-maintenance.json") == {"ok": True}
    browser = load(f"{fault}-browser-cold.json")
    assert browser["operation"] == browser["activeGeneration"] == operation
    assert browser["state"] == "APPLIED" and browser["observedActive"]
    assert browser["blockingOperationId"] is None
    assert browser["after"] == [fingerprint, fingerprint]
    assert browser["originalCsr"] == verified["csr"] and browser["csrState"] == "STAGED"
    assert browser["uploadOperation"] == verified["importOperation"] and browser["uploadState"] == "APPLIED"
    assert browser["initialization"] == setup_id and browser["initializationState"] == "APPLIED"
    assert browser["writes"] == []
assert "EOF while parsing" in read("selector-invalid-json-native.log")
assert "Too many levels of symbolic links" in read("selector-dangling-link-native.log")
for fault in ("server-key-missing", "client-ca-missing"):
    assert "No such file or directory" in read(f"{fault}-native.log")
assert "TLS generation fingerprint mismatch" in read("server-cert-replaced-native.log")

def public_key(filename):
    return subprocess.check_output(["openssl", "x509", "-in", str(root / filename), "-pubkey", "-noout"])


assert public_key("same-key-replacement-public.pem") == public_key("successor-public.pem")
assert ssl.PEM_cert_to_DER_cert(read("same-key-replacement-public.pem")) != ssl.PEM_cert_to_DER_cert(read("successor-public.pem"))
assert read("protected-before.txt") == read("protected-after.txt")
for item in ("orb-running.tsv", "docker-running.txt", "parallels-running.txt"):
    assert read(f"before-{item}") == read(f"after-{item}")
parked = read("parked.tsv").splitlines()
assert len(parked) == 2
assert all(line.split()[1:] == ["exited", "0", "false"] for line in parked)
codes = dict(row.split("\t") for row in read("exit-codes.tsv").splitlines())
for fault in faults:
    assert codes[f"{fault}-native-startup-rejection"] == "1"
    assert codes[f"{fault}-https-unavailable"] != "0"
    assert codes[f"{fault}-browser-original-and-both-tls"] == "0"
assert codes["five-faults-same-root-original-state-continuity"] == codes["r202-containers-parked-and-r21-r190-unchanged"] == "0"
print("R202 five installed faults, original file continuity, TLS, browser and protected scenes passed")
