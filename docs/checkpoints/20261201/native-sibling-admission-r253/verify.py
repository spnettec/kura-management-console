"""Verify the recorded R253 Debian package transition and actual provider availability."""
import json
from pathlib import Path
import re

directory = Path(__file__).resolve().parent


def read(name):
    return (directory / name).read_text()


def prove(text, expression):
    assert re.search(expression, text, flags=re.MULTILINE), expression


exit_codes = {name: int(code) for name, code in
              (row.split("\t") for row in read("exit-codes.tsv").splitlines())}
for action in (
        "build-support", "core-reactor", "core-deb", "arm64-launcher-umask", "agent-source", "agent-repack",
        "install", "installed-pair", "seed-position", "upgrade-unpack", "unpack-poweroff",
        "cold-read-unpacked", "cold-unpacked", "actual-postinst-refusal", "half-configured-main",
        "finish-position-configure", "six-base-payloads", "final-poweroff", "cold-read-installed",
        "protected-after"):
    assert exit_codes.get(action) == 0, action

cold = read("cold-unpacked.log")
half = read("half-configured-main.log")
installed = read("finish-position-configure.log")
agent_generations = []
for observation in (cold, half, installed):
    prove(observation, "^NoNewPrivs:\\s+1$")
    prove(observation, "^Recovery HTTPS 200$")
    prove(observation, r'"agentAvailable": true, "kuraAvailable": true')
    for sibling in ("networking", "management-ui", "deployment", "wires"):
        prove(observation, f"^generated companion {sibling} present$")
    agent = re.search(r"MainPID=(\d+)\nNRestarts=0\nInvocationID=([0-9a-f]{32})", observation)
    assert agent
    agent_generations.append(agent.groups())
assert len(set(agent_generations)) == 1

for observation in (cold, half):
    prove(observation, "^.*Debian sibling 'position' is not configured; deferring its bundles$")
    prove(observation, "^position=absent$")
    assert "/siblings/position/" not in observation
    assert "provider=org.eclipse.kura.linux.position.gpsd.GpsdPositionProvider" not in observation
failure = read("actual-postinst-refusal.log")
prove(failure, "^postinst_dpkg_rc=1$")
prove(failure, "status half-configured kura-position:")
prove(installed, "^bundle=org.eclipse.kura.linux.position state=32 version=2.0.0.202612032113")
prove(installed, "^locked=true$")
prove(installed, "^position-jar-count=4$")
prove(installed, "^latitude=44[.]3875$")
peer = next(json.loads(row) for row in cold.splitlines() if row.startswith('{"class": "TPV"'))
for coordinate, key in (("latitude", "lat"), ("longitude", "lon")):
    value = float(re.search(f"^{coordinate}=([^\\n]+)", installed, flags=re.MULTILINE)[1])
    assert abs(value - peer[key]) < 1e-7
prove(installed, r"^utc=.+[.]250$")
assert sum(row.startswith("PAYLOAD\t") for row in read("installed-payloads.tsv").splitlines()) == 265

before, after = (read(file).splitlines() for file in ("cold-read-unpacked.log", "cold-read-installed.log"))
assert before[0] == after[0] and before[0].endswith("exited 0 130 false")
assert before[-2:] == after[-2:] and all(row.startswith("snapshot ") for row in after[-2:])
assert "Status: install ok unpacked" in next(row for row in before if row.startswith("kura-position "))
assert "Status: install ok installed" in next(row for row in after if row.startswith("kura-position "))
assert read("protected-before.log") == read("protected-after.log")
assert read("r252-before") == read("r252-after")
assert read("r229-before") == read("r229-after")
print("R253: real unpacked and half-configured exclusion, GPSD recovery, original snapshots and protected scenes verified")
