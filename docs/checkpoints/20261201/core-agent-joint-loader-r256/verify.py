"""Verify the R255 preserved refusal and R256 completed package maintenance evidence."""
import json
from pathlib import Path
import re

directory = Path(__file__).resolve().parent


def read(name):
    return (directory / name).read_text()


def codes(name):
    return {label: int(value) for label, value in
            (line.split("\t") for line in read(name).splitlines())}


a = codes("r255-exit-codes.tsv")
assert a["agent-before-core-refused"] == 0 and a["agent-unpack"] == 1
assert a["park-retained-pending"] == 0
assert "authority_core" in read("r255-agent-unpack.log")
assert "R255 original pending ef60c3c4-6dca-466d-81a0-b4c1a6427e34 " in read("final-signed-root.log")

b = codes("exit-codes.tsv")
for action in ("native-source-regressions", "paired-authority-prepare", "agent-arm64-deb",
               "core-unpack", "before-cold-poweroff", "unpacked-cold-proof", "cold-pid1",
               "core-cold-configure", "material-sockets-drained", "agent-unpack-after-drain",
               "agent-configure", "final-live-after-ready", "signed-core", "final-payloads",
               "final-poweroff", "cold-final-proof", "protected-after", "final-signed-root"):
    assert b[action] == 0, action
assert b["agent-unpack"] == 1 and "stop and drain the original material sockets" in read("agent-unpack.log")
assert "UnitFileState=masked" in read("cold-pid1.log")
assert sum(map(int, re.findall(r"^Ran (\d+) tests", read("native-source-regressions.log"), re.M))) == 110

op = "5d17f7d2-e4d3-431c-b69c-a4c43ddb4a14"
checks = [json.loads(row) for row in read("agent-configure.log").splitlines() if row.startswith("{")]
assert len(checks) == 2 and checks[0] == checks[1]
assert checks[0] == dict(schemaVersion=1, requestId=op, state="APPLIED", unitStarted=False, replayed=False)

live = read("final-live-after-ready.log")
assert '"agentAvailable": true, "kuraAvailable": true' in live
assert 'remote enabled=false' in live and 'Recovery HTTPS 200' in live
assert live.count('"currentReadiness": "READY"') == 4
assert 'position-jar-count=4' in live and sum(
    row.startswith("PAYLOAD\t") for row in read("installed-payloads.tsv").splitlines()) == 265
gpsd = next(json.loads(line) for line in read("final-live-pair.log").splitlines() if line.startswith('{"class"'))
for key, label in (("lat", "latitude"), ("lon", "longitude")):
    actual = float(re.search(f"^{label}=([^\\n]+)", live, flags=re.M)[1])
    assert abs(actual - gpsd[key]) < 1e-7

signed = read("signed-core.log").splitlines()
assert [r.split()[0] for r in signed] == ["ready", "brokers-resumed", "configured", "upgrade-capture"]
assert len({r.split()[1] for r in signed}) == 1
assert all("R256 " + row in read("final-signed-root.log") for row in signed)
pre, post = [read(name).splitlines() for name in ("unpacked-cold-proof.log", "cold-final-proof.log")]
assert pre[0] == post[0] and post[0].endswith("exited 0 130 false []")
assert "kura-core Status: install ok unpacked" in "\n".join(pre)
assert "kura-management-agent Status: install ok installed Version: 0.1.0~r256.5fb52a0-1" in "\n".join(post)
assert {row for row in pre if row.startswith("cold ") and "/var/lib/kura-management-agent-admin/" in row
        and ".source-update-pending.json" not in row} == {
    row for row in post if row.startswith("cold ") and "/var/lib/kura-management-agent-admin/" in row
    and "/source-pairs/" not in row}
assert read("protected-before.log") == read("protected-after.log")
assert read("newer-protected-before") == read("newer-protected-after")
print("R255 original pending and R256 cross-loader maintenance, signatures, original authorizations and GPSD verified")
