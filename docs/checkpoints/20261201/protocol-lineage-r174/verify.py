"""Cold comparison of registered protocol artifacts, mixed releases and tasks."""
import json
from pathlib import Path

evidence = Path(__file__).resolve().parent


def lines(name):
    return (evidence / name).read_text().splitlines()


def record(name):
    return json.loads((evidence / (name + ".json")).read_text())


def rows(name):
    return {row.split("|", 1)[0]: row for row in lines(name + "-task-rows.txt")}


def results(name):
    return {value["id"]: value for value in map(json.loads, lines(name + ".jsonl"))}


for name in ("artifacts", "install", "bind-and-review", "center-successor", "mixed-continuity",
             "mixed-browser", "prepare-native-agent", "unpack-native-agent", "configure-native-agent",
             "agent-successor", "current-browser"):
    assert dict(row.split("\t") for row in lines("command-exits.tsv")[1:])[name] == "0", name

before, mixed, current = map(rows, ("before", "mixed-complete", "final"))
assert (len(before), len(mixed), len(current)) == (3, 5, 7)
assert before.items() <= mixed.items() <= current.items()
assert all("|SUCCEEDED|" in row for row in current.values())
assert lines("before-agent-state.txt") == lines("mixed-agent-state.txt")
assert lines("before-agent-state.txt")[1].split()[0] == lines("old-agent-elf.sha256")[0].split()[0]
assert lines("final-agent-state.txt")[1].split()[0] == lines("new-agent-elf.sha256")[0].split()[0]
for suffix in ("center-state", "db-key-check"):
    assert lines("before-" + suffix + ".txt") == lines("final-" + suffix + ".txt")
bindings = [lines(phase + "-registration.txt")[0].split("|") for phase in ("before", "mixed-complete", "final")]
assert bindings[0][:3] == bindings[1][:3] == bindings[2][:3]
assert len({entry[3] for entry in bindings}) == 3
assert lines("identity-in.txt") == lines("identity-out.txt")
assert results("mixed-originals").items() <= results("current-originals").items()
assert results("mixed-current-tasks").items() <= results("current-originals").items()
assert set(results("current-current-tasks")) == current.keys() - mixed.keys()

freeze = record("center-frozen")
complete = record("center-maintenance-complete")
assert freeze["operationId"] == complete["operationId"]
assert freeze["phase"] == "FROZEN" and complete["state"] == "APPLIED"
agent = record("agent-original-admission")
result = record("agent-published-state")
assert result["requestId"] == agent["requestId"] and result["state"] == "APPLIED"
assert not result["unitStarted"]
inventory = agent["retainedBusiness"]["report"]
assert inventory["executionStates"] == {"SUCCEEDED": 5}
assert inventory["unresolvedExecutions"] == 0 and not inventory["replayPerformed"]
assert record("agent-on-center")["kuraAvailable"] is True
print("Three material cohorts, seven task receipts, three authenticated epochs and both original maintenance numbers verified")
