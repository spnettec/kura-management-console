import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


def digest(value):
    body = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(body).hexdigest()


def message_readback(name):
    return dict(line.split("=", 1) for line in read(name).splitlines()
                if "=" in line and not line.startswith("kura-sqlite-dp="))


operation = json.loads(read("browser-stopped.json"))["operationId"]
assert json.loads(read("browser-activated.json"))["operationId"] == operation
observed, original = (json.loads(line) for line in read("final-original.log").splitlines())
assert observed["operationId"] == original["operationId"] == operation
assert observed["state"] == "ACTIVATED" and observed["currentStopped"] is False
stop = original["stopIntent"]
start = original["activationIntent"]
assert stop["scope"]["root"] == [240, 12130864]
assert stop["scope"]["bootId"] == start["bootId"]
assert len(stop["units"]) == 4 and stop["units"] == start["units"]
assert original["stopReceipt"] == {"intentSha256": digest(stop), "returnCode": 0}
assert start["stopReceiptSha256"] == digest(original["stopReceipt"])
assert original["activationReceipt"] == {"intentSha256": digest(start), "returnCode": 0}

seed = message_readback("storage-seed.log")
after = message_readback("storage-after.log")
assert seed.pop("main") != after.pop("main")
assert seed == after
assert after["cipherVersion"] == "4.6.1 community"
assert after["provider"] == "org.eclipse.kura.db.sqlite.provider"
assert after["receipt"] == "CORE_COMMITTED"
assert after["qos"] == "1" and after["messageId"] == "1"
retained = read("deployment-retained.log")
for cmd in ("deployment-remove", "deployment-purge", "sqlcipher-purge", "deployment-unpack",
            "sqlcipher-install", "deployment-configure"):
    assert f"COMMAND\t{cmd}\t0" in retained
assert "Stock SQLite cannot read the original encrypted file" in retained
assert "90-kura-deployment-maintenance.conf" in retained
assert f"/var/lib/yofc-gateway-maintenance/operations/{operation}.json: OK" in retained
assert "Original Kura peer scope changed" in read("old-peer-refusal.log")
assert "R017 maintenance records absent" in read("old-peer-refusal.log")

for mapping in ("native-mapped.log", "native-after.log"):
    mapped = read(mapping)
    assert "noexec" in mapped and "cache 700 kurad" in mapped
    assert "/var/cache/kura-main-framework/" in mapped and ".so: OK" in mapped
assert "Bundle-NativeCode:" in read("dp-payload.tsv")
assert "libsqlcipher.so.1" in read("dp-jni-successor-elf.log")
assert "Tests run: 83, Failures: 0" in read("build-results.log")
assert "Tests run: 42, Failures: 0" in read("build-results.log")
assert "Recovery HTTPS 200" in read("main-after.log")
assert sum(line.startswith("PAYLOAD\t") for line in read("installed-payload.log").splitlines()) == 273
for label in ("gwt-upload", "storage-seed", "browser-stop", "deployment-retained", "browser-activate",
              "storage-after", "gwt-cold-observe", "installed-payload", "cleanup-guest", "park"):
    assert f"{label}\t0" in read("exit-codes.tsv").splitlines(), label
assert read("id").strip() + " exited 0" in read("parked")
assert read("first-id").strip() + " exited 0" in read("first-parked")
print("R177: SQLCipher JNI, original R017 receipt, encrypted QoS 1 continuity and 273 installed files")
