import hashlib
import json
import sys
from pathlib import Path
from uuid import UUID

e = Path(sys.argv[1])
def load(name):
    return json.loads((e / name).read_text())
rows = [line.split("\t") for line in (e / "operations.tsv").read_text().splitlines()]
assert len(rows) == 66
assert [int(row[0]) for row in rows] == list(range(1,67))
ids = [str(UUID(row[1])) for row in rows]
assert len(set(ids)) == 66
assert all(row[2] == "ROOT_ORIGINAL_SUCCEEDED" for row in rows[:64] + rows[65:])
assert rows[64][2] != "ROOT_ORIGINAL_SUCCEEDED"
old = set(ids[:64])
first, blocked, new = ids[0],ids[64],ids[65]
stages = {stage:load("history-" + stage + ".json") for stage in ["full","refused","archived","continued","cold"]}
full = stages["full"]
for name,state in stages.items():
    before_new = name in ("full","refused","archived")
    expected = old if before_new else old | {new}
    assert set(state["rootIds"]) == expected, name
    assert set(state["localIds"]) == expected, name
    assert blocked not in state["rootIds"]
    assert state["originalFiles"] == full["originalFiles"] and state["startups"] == full["startups"], name
    assert all(state["originalFileSets"][number] == full["originalFileSets"][number] for number in old), name
    assert state["root"] == full["root"] and state["machineSha256"] == full["machineSha256"]
    if name != "cold":
        assert state["main"] == full["main"] and state["boot"] == full["boot"]
    else:
        assert state["boot"] != full["boot"]
archive = load("browser-archive-1.json")
cold = load("browser-cold-2.json")
assert archive["pass"] and cold["pass"] and cold["sameArchive"] == archive["archiveId"]
assert len(stages["archived"]["archives"]) >= 3 and not full["archives"]
assert stages["cold"]["archives"] == stages["continued"]["archives"]
assert archive["pages"]["physicalEntries"] == sum(archive["pages"]["counts"])
assert all(read <= 20 for read in archive["pages"]["counts"])
dispatches = [line.split("\t") for line in (e / "dispatches.tsv").read_text().splitlines()]
assert len(dispatches)==66 and ids == [row[1] for row in dispatches]
print(json.dumps({"sameRoot":full["root"],"initialMain":full["main"],"coldMain":stages["cold"]["main"],
 "retainedOriginalsUnchanged":64,"physicalAfter":65,"neverEnteredOperations":blocked,"newId":new,"firstArchived":first,
 "archiveId":archive["archiveId"],"pageSizes":archive["pages"]["counts"],"archiveFiles":list(stages["archived"]["archives"]),
 "reservationResult":load("browser-post-1.json").get("originalCapacityResult"),"activeBefore":64,"activeAfter":64},indent=2))
