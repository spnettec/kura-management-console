"""Recheck the de-identified R252 evidence without a running gateway."""
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


def field(observation, name):
    return next(row.split("=", 1)[1] for row in observation.splitlines() if row.startswith(name + "="))


codes = {label: int(code) for label, code in
         (row.split("\t") for row in read("exit-codes.tsv").splitlines())}
for required in (
        "install", "position-build-online", "original-position-install", "configure-position-v2", "old-position",
        "position-package-pair-fixed", "position-unpack", "cold-poweroff", "cold-read-unpacked",
        "unpacked-live-position", "cold-controlled-stop", "position-configure-controlled",
        "successor-position", "successor-main", "position-remove", "absent-position", "position-purge",
        "position-reinstall", "retained-position", "retained-main", "expired-position", "installed-all",
        "final-cold-check", "post-protected"):
    assert codes[required] == 0, required

early = read("unpacked-live-position.log")
current = read("successor-position.log")
old = read("old-position.log")
retained = read("retained-position.log")
expected = read("position-successor-digest.txt").strip()
assert expected == read("stopped-package-digest.txt").strip()
assert "position-successor.deb: OK" in read("position-package-pair-fixed.log")
for state in (early, current, retained):
    assert "bundle=org.eclipse.kura.linux.position state=32 version=2.0.0.202612032113 " in state
    assert field(state, "locked") == "true"
    assert "789eb0e1ca6b354b2a03557802325f474546b902aea4fa5fdaa1e4f0d2e75bbc" in state
assert "bundle=org.eclipse.kura.linux.position state=32 version=2.0.0.202612010833 " in old
assert len({field(old, "main"), field(early, "main"), field(current, "main"), field(retained, "main")}) == 4
assert "unpacked 2.0.0+api2~git20261203211353.9a6c0ea-1" in read("position-configure-cold-state.log")
for phase, product in (("initial", old), ("successor", current), ("retained", retained)):
    line = next(row for row in read(f"gpsd-{phase}.log").splitlines() if row.startswith("{"))
    peer = json.loads(line)
    for actual, expected in (("latitude", "lat"), ("longitude", "lon")):
        assert abs(float(field(product, actual)) - peer[expected]) < 1e-7
    assert field(product, "utc").endswith(".250"), phase
assert field(read("absent-position.log"), "position") == "absent"
assert field(read("expired-position.log"), "locked") == "false"

before, after = [read(f).splitlines() for f in ("cold-read-unpacked.log", "final-cold-check.log")]
assert before[0] == after[0]
assert before[0].endswith("exited 0 130 false")
assert before[-2:] == after[-2:] and all(row.startswith("snapshot ") for row in after[-2:])
assert re.search(r"kura-position Status: install ok unpacked", "\n".join(before))
assert re.search(r"kura-position Status: install ok installed", "\n".join(after))
assert sum(line.startswith("PAYLOAD\t") for line in read("installed-payloads.tsv").splitlines()) == 265
assert "NRestarts=0" in read("final-agent-verified.log")
assert "MainPID=668" in read("final-agent-verified.log")
print("R252: original and successor fixes, premature load, six base packages, retention and both snapshots verified")
