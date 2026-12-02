import csv
import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent


def load(name):
    return json.loads((root / name).read_text())


def rows(name):
    with (root / name).open(newline="") as source:
        return {row["name"]: row for row in csv.DictReader(source)}


original = rows("channels-input.csv")
exported = rows("channels-exported.csv")
assert original.keys() == exported.keys() == {"sample175", "readonly175"}
for name, fields in original.items():
    assert {field: exported[name][field] for field in fields} == fields
assert {name: row["type"] for name, row in exported.items()} == {
    "sample175": "READ_WRITE", "readonly175": "READ",
}

for name in ("peer-initial", "peer-before-apply", "peer-after-browser", "peer-after-restart"):
    expected = 17511 if name in ("peer-initial", "peer-before-apply") else 17521
    assert load(name + ".json") == {"sample": expected, "readOnly": 17512}
for name in ("data-values", "cold-values", "cold-zh-values"):
    assert load(name + ".json") == {"sample": "17521", "readOnly": 17512}
assert load("invalid-upload-http.json")["status"] == 500
assert "Validation exception on CSV file." in (root / "invalid-csv-server.log").read_text()
actions = Counter(json.loads(line)["action"] for line in (root / "browser-dispatch.jsonl").read_text().splitlines())
assert actions == {"create-driver": 1, "apply-driver": 1, "create-asset": 1,
                   "upload-channels": 2, "apply-channels": 1, "upload-invalid-csv": 1, "write-sample": 1}

before, after = [
    (root / f"main-{phase}-fixture-restart.log").read_text().splitlines()
    for phase in ("before", "after")
]
for state in (before, after):
    assert "root=240:12093673" in state
    assert "User=kurad" in state and "User=kura-management-agent" in state
    assert "lease=/run/kura-key-service/writers/lease.lock" in state
    assert any(line.startswith("lock:") for line in state)
    assert any(":443" in line for line in state)
for field in ("MainPID=", "InvocationID="):
    assert next(line for line in before if line.startswith(field)) != next(
        line for line in after if line.startswith(field)
    )
snapshot = lambda state: next(line for line in state if "snapshot_" in line)
assert snapshot(before) == snapshot(after)

exits = dict(line.split("\t") for line in (root / "command-exits.tsv").read_text().splitlines())
for phase in (
    "install", "installed-packages", "installed-opcua", "opc-install", "peer-build", "driver", "configure",
    "inspect-asset", "channels", "bad-csv", "data", "main-fixture-restart", "main-before-fixture-restart",
    "main-after-fixture-restart", "cold", "cold-zh", "peer-stop", "park",
):
    assert exits[phase] == "0", phase
for phase in ("driver-first", "driver-second", "driver-third", "asset", "channels-first"):
    assert exits[phase] == "1", phase
scene = (root / "final-scene.log").read_text()
assert f"{(root / 'id').read_text().strip()} exited 0" in scene
assert f"{(root / 'peer-id').read_text().strip()} exited 137" in scene
assert "yofc-publication-r21-20261201" in scene
assert len((root / "installed-packages.tsv").read_text().splitlines()) == 7
assert len((root / "installed-opcua.tsv").read_text().splitlines()) == 6
print("R175: seven packages, verified CSV, separate OPC UA client and same-root bilingual cold read")
