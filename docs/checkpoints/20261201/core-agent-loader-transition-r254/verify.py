"""Verify the retained R254 evidence without launching a gateway."""
import json
from pathlib import Path
import re

directory = Path(__file__).resolve().parent


def read(name):
    return (directory / name).read_text()


def must(text, pattern):
    assert re.search(pattern, text, flags=re.MULTILINE), pattern


codes = {action: int(code) for action, code in
         (line.split("\t") for line in read("exit-codes.tsv").splitlines())}
for required in (
        "install", "next-installed-archive-pins", "original-site-data", "native-loader-review",
        "native-agent-raw-refusal", "native-changed-loader-refused", "build-support", "core-reactor",
        "core-deb", "arm64-launcher", "fixed-core-loader", "native-unpacked-preserved",
        "unpack-poweroff", "cold-unpacked-evidence", "cold-root-identity", "native-core-configure",
        "position-negative-start", "signed-configure", "successor-gpsd", "final-position-observe",
        "final-payloads", "final-poweroff", "cold-installed-evidence", "signed-stopped", "protected-after"):
    assert codes.get(required) == 0, required

must(read("native-changed-loader-refused.log"),
     r"exit=1 Native agent setup refused: A Java/Core cohort change requires its separate native maintenance flow$")
must(read("native-agent-raw-refusal.log"), "^actual_agent_dpkg_rc=1$")
loader = "547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033"
must(read("fixed-core-loader.log"), "^" + loader + "$")
for filename in ("native-core-configure.log", "position-negative-start.log", "final-position-positive.log"):
    must(read(filename), r'"coreLoaderSha256": "' + loader + '"')

guard = read("position-negative-start.log")
must(guard, "^position=absent$")
assert "/siblings/position/" not in guard
for sibling in ("networking", "management-ui", "deployment", "wires"):
    must(guard, "^active list contains " + sibling + "$")
live = read("final-position-observe.log")
must(live, "^locked=true$")
must(live, r'"agentAvailable": true, "kuraAvailable": true')
must(live, r'"currentReadiness": "READY"')
must(live, "^position-jar-count=4$")
peer = next(json.loads(line) for line in read("successor-gpsd.log").splitlines() if line.startswith("{"))
for key, value in (("latitude", "lat"), ("longitude", "lon")):
    actual = float(re.search(f"^{key}=([^\\n]+)", live, flags=re.MULTILINE)[1])
    assert abs(actual - peer[value]) < 1e-7

before, after = (read(name).splitlines() for name in ("cold-unpacked-evidence.log", "cold-installed-evidence.log"))
assert before[0] == after[0] and before[0].endswith("exited 0 130 false []")
assert [line.split()[2:] for line in before[1:3]] == [
    [line.split()[2].replace("/opt/eclipse/kura/user/", "/opt/eclipse/.kura-preserve/user/"), line.split()[3]]
    for line in after[1:3]]
assert "kura-core Status: install ok unpacked" in before[3]
assert "kura-core Status: install ok installed" in after[3]
assert before[4] == after[4] == "kura-management-agent Status: install ok installed Version: 0.1.0~r248.fe43055-1"
assert read("signed-configure.log") == read("signed-stopped.log")
receipts = read("signed-configure.log").splitlines()
assert [row.split()[0] for row in receipts] == ["ready", "brokers-resumed", "configured"]
assert len({row.split()[1] for row in receipts}) == 1
assert sum(row.startswith("PAYLOAD\t") for row in read("installed-payloads.tsv").splitlines()) == 265
assert read("protected-before.log") == read("protected-after.log")
for site in ("r229", "r252", "r253"):
    assert read(f"{site}-before") == read(f"{site}-after")
print("R254: changed-loader refusal, stable loader, same-Root native maintenance, Position and original receipts verified")
