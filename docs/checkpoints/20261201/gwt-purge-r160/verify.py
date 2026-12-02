"""Check retained R160 package, binding, task, and process receipts offline."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

base = Path(__file__).resolve().parent


def read(name):
    return (base / name).read_text()


def record(name):
    return json.loads(read(name))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contains(name, *fragments):
    data = read(name)
    for fragment in fragments:
        require(fragment in data, f"{name}: missing {fragment}")


for line in read("SHA256SUMS").splitlines():
    expected, name = line.split("  ", 1)
    require(hashlib.sha256((base / name).read_bytes()).hexdigest() == expected, name)
gateway = "yofc-r160-gw"
enrollment = record("public/enrollment.json")
sys.path.insert(0, str(base.parents[2] / "e2e-scripts-20261126"))
from enrollment_evidence import verify_enrollment
public = base / "public"
values = verify_enrollment(public, gateway, public / "client-ca.pem", enrollment["verifiedAt"], require_stage=True)
require(tuple(values) == tuple(enrollment[name] for name in ("requestId", "spkiSha256", "certificateSha256")), "certificate chain")
registration = record("public/registration.json")
expected = registration["receipt"]
require(registration["registerStatus"] == 201 and registration["readStatus"] == 200
        and registration["onlineBeforeBind"] is False, "registration")
require(expected == {"id": gateway, "bindingGeneration": 1,
                     "certificateSha256": enrollment["certificateSha256"]}, "identity")
require(read("read-bind.txt") == read("public/bind.txt"), "restored binding")
contains("identity-in.txt", enrollment["requestId"])
states = ["bound", "resume-absent", "first-reinstall", "direct-purge-absent", "final-reinstall"]
agents = set()
mains = set()
for phase in states:
    sample = record(phase + "-center.json")
    require(all(sample[k] == v for k, v in expected.items()), phase)
    require(sample["online"] is True and sample["kuraAvailable"] is True, phase)
    services = read(phase + "-services.txt")
    agents.add(re.search(r"AgentInvocation=(\w+)", services)[1])
    mains.add(re.search(r"MainPID=(\d+)", services)[1])
    contains(phase + "-services.txt", "0000000000000000", "NoNewPrivs:")
require(len(agents) == 1 and len(mains) == len(states), "Agent and Main lifetimes")
contains("interrupt.log", "rc=1", "half-installed", "Registry=networking,management-ui,deployment,wires", "GWT-JARs=0")
contains("resume.log", "config-files", "not-installed", "Registry=networking,deployment,wires")
contains("direct-purge.log", "not-installed", "Registry=networking,deployment,wires", "GWT-JARs=0")
for phase in ("resume", "direct-purge"):
    contains(phase + "-main.log", "lease=/run/kura-key-service/writers/lease.lock", "Recovery HTTPS 200")
contains("resume-main.log", "GET /admin/auth curl_rc=0 http=404")
contains("direct-purge-main.log", "GET /admin/auth curl_rc=7 http=000")
for phase in ("first", "final"):
    contains(phase + "-reinstall.log", "install ok installed", "GWT-JARs=2", "Registry=networking,deployment,wires,management-ui")
    contains(phase + "-main.log", "Recovery HTTPS 200", "org.eclipse.kura.script.provider")
tasks = {row[0]: row for row in csv.reader(read("tasks-db.txt").splitlines(), delimiter="|")}
require(len(tasks) == 3, "task count")
require({row[2] for row in tasks.values()} == {"1", "3", "4"}, "operation ids")
for row in tasks.values():
    require(row[1] == gateway and row[3:5] == ["SUCCEEDED", "1"], "database receipt")
events = [json.loads(line) for name in ("gui-read-task-receipts.jsonl", "gui-network-read-receipts.jsonl")
          for line in read(name).splitlines()]
for key in tasks:
    matches = [e for e in events if e["id"] == key]
    require(any(e.get("httpStatus") == 202 for e in matches) and
            any(e.get("state") == "SUCCEEDED" for e in matches), key)
require(all(line.endswith("\t0") for line in read("exit-codes.tsv").splitlines()), "phase exit")
require(read("park.txt").count("exited 0") == 3, "parked containers")
print("R160 verified: 5 online observations, one Agent invocation, 3 center tasks, 2 GWT purge cycles.")
