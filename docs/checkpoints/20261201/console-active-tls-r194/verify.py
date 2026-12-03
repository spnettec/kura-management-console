#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def content(name):
    return (ROOT / name).read_bytes()


def parsed(name):
    return json.loads(content(name))


def same(filenames):
    files = iter(filenames)
    first = content(next(files))
    assert all(content(name) == first for name in files)


def stamps(name):
    return {
        path: (identity, sha256)
        for path, identity, sha256 in (
            line.split("\t") for line in content(name).decode().splitlines()[1:]
        )
    }


before = parsed("verified.json")
after = parsed("browser-cold.json")
selector = parsed("active-selector.json")
seed = parsed("browser-recovered-setup.json")
assert seed["initializeHttp"] == 200
assert [row["kind"] for row in seed["dispatched"]] == ["pair", "operations"]
assert seed["dispatched"][1]["operationId"] == before["initialization"]["operationId"] == after["initialization"]
assert [row["method"] for row in before["writes"]] == ["POST", "PUT", "POST", "POST"]
assert before["writes"][1]["operationId"] == before["importOperation"] == after["uploadOperation"]
assert before["writes"][3]["operationId"] == before["operation"] == after["operation"]
assert before["operation"] == selector["id"] == after["activeGeneration"]
assert before["csr"] == after["originalCsr"]
assert before["state"] == after["state"] == after["uploadState"] == after["initializationState"] == "APPLIED"
assert before["originalCsrState"] == after["csrState"] == "STAGED"
assert after["observedActive"] and not after["writes"]
assert before["caBefore"] == before["caAfter"] == after["caFingerprint"]
assert before["stagedServesOld"]
assert before["before"][0] == before["before"][1] != selector["tls"]["fingerprint"]
assert before["after"] == after["after"] == [selector["tls"]["fingerprint"]] * 2
leaf_der = subprocess.check_output(
    ["openssl", "x509", "-in", ROOT / "renewal-public.pem", "-outform", "DER"]
)
assert hashlib.sha256(leaf_der).hexdigest() == selector["tls"]["fingerprint"]
assert hashlib.sha256(content("renewal-public.csr")).hexdigest() == before["csrSha256"]

assert content("fault-container-state.txt") == b"exited 1 false\n"
assert b"No such file or directory (os error 2)" in content("fault-native.log")
assert b"curl: (35)" in content("fault-readiness.log")
same(["before-ready.json", "restored-ready.json"])
same(["before-db.txt", "fault-db.txt", "restored-db.txt"])
same(["before-stamps.tsv", "restored-before-start-stamps.tsv", "restored-after-start-stamps.tsv"])
initial = stamps("before-stamps.tsv")
missing = stamps("fault-stamps.tsv")
leaf = "tls-generations/" + selector["tls"]["id"] + "/server.pem"
assert set(initial) - set(missing) == {leaf}
assert missing == {name: stamp for name, stamp in initial.items() if name != leaf}
assert f"installation-generations/{after['initialization']}/server.pem" in missing
assert f"tls-operations/{after['operation']}.receipt.json" in missing
assert len([path for path in missing if path.startswith(f"server-csr-requests/{after['originalCsr']}/")]) > 5
removed = content("quarantined-leaf.tsv").decode().strip().split("\t")
restored = content("restored-leaf.tsv").decode().strip().split("\t")
assert removed == [restored[1], restored[0], restored[2], restored[3]]
assert removed[0] == leaf and removed[2] == initial[leaf][0].split()[0]
assert removed[3] == initial[leaf][1] == hashlib.sha256(content("renewal-public.pem")).hexdigest()
assert content("before-process.tsv").split()[0] == content("restored-process.tsv").split()[0]
assert content("before-process.tsv") != content("restored-process.tsv")

same(["before-docker-running.txt", "after-docker-running.txt"])
same(["before-orb-running.tsv", "after-orb-running.tsv"])
same(["before-parallels-running.txt", "after-parallels-running.txt"])
same(["before-r21-boot.txt", "after-r21-boot.txt"])
assert content("after-r190.txt") == content("before-r190.txt") + b"root=246:12555351\n"
assert all(b" exited 0 false " in row for row in content("parked.tsv").splitlines())

print("R194 active TLS rejection, exact original bytes and cold receipts verified")
