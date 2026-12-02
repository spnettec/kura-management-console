"""Reconcile R161 public records without starting the center or any gateway."""
from pathlib import Path
import hashlib
import json
import re

here = Path(__file__).resolve().parent


def read(name):
    return (here / name).read_text()


def check(condition, message):
    if not condition:
        raise ValueError(message)


for entry in read("SHA256SUMS").splitlines():
    digest, name = entry.split("  ", 1)
    check(hashlib.sha256((here / name).read_bytes()).hexdigest() == digest, name)
previous = json.loads(read("previous-layers.json"))
current = json.loads(read("candidate-layers.json"))
check(current["platform"] == previous["platform"] == "linux/arm64", "platform")
check(current["layers"] == previous["layers"] and len(current["layers"]) == 8, "layers")
for name, revision, artifact in (("previous", "baseline", previous), ("candidate", "candidate-source", current)):
    check(read(revision).strip() == artifact["revision"], "source")
    check("writing image " + artifact["image"] in read("build-" + name + ".txt"), "build result")
    check(artifact["image"] in read("retained-images.tsv"), "retention")
release = json.loads(read("candidate/console-release.json"))
check(release == {k: current[k] for k in ("image", "revision")}, "selected build")
started = json.loads(read("candidate/console-started.json"))
check(started == json.loads(read("candidate/console-final.json")), "running identity")
cid = started["container"]
check(started == {**release, "container": cid} and re.fullmatch(r"[0-9a-f]{64}", cid), "runtime receipt")
check(cid in read("candidate/containers.txt") and current["image"] in read("candidate/containers.txt"), "docker inspect")
check("pair ok" in read("candidate/setup.log") and "SETUP-ROUTES-RETIRED" in read("candidate/setup.log"), "setup")
check("login ok: r161-admin" in read("candidate/login.log"), "operations login")
check(read("candidate/park.txt").count("exited 0") == 2 and cid in read("candidate/park.txt"), "park")
codes = dict(line.split("\t") for line in read("exit-codes.tsv").splitlines())
for name in ("actual", "build", "build-candidate", "candidate", "preservation", "regression-final", "cache"):
    check(codes[name] == "0", name)
for name in ("wrong-revision", "replaced", "stopped"):
    check(codes[name] == "1", name)
check(codes["rebuild-1"] == codes["rebuild-2"] == "42", "failure propagation")
check(read("retained.txt").count(": OK") == 4, "prior files")
check(len(read("six-inputs.tsv").splitlines()) == 6, "gateway release inputs")
print("Verified both ARM64 builds, candidate setup and login, runtime identity, rejection and preservation records.")
