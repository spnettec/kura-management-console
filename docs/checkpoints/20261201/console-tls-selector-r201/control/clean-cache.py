import json
from pathlib import Path
import subprocess


root = Path(__file__).resolve().parent.parent
evidence = root / "evidence"
docker = ["docker", "--context", "orbstack", "buildx"]
cache_id = "pkvmboq8sje1mhg0m0q35y653"
build_id = "3e80x5ymo34da39egyftiv3qv"


def cache_rows():
    output = subprocess.check_output(
        [*docker, "du", "--builder", "orbstack", "--filter", f"id={cache_id}", "--format", "{{json .}}"],
        text=True,
    )
    return [json.loads(line) for line in output.splitlines() if line.strip()]


def available_kib():
    return int(subprocess.check_output(["df", "-Pk", str(root)], text=True).splitlines()[-1].split()[3])


row, = cache_rows()
assert row["ID"] == cache_id and row["Reclaimable"] and not row["Shared"]
assert row["CreatedAt"] == "2026-12-03 08:50:07.274639468 +0000 UTC"
assert row["Description"] == "mount / from exec /bin/sh -c cargo build --release --workspace --locked --message-format=json"
history = subprocess.check_output([*docker, "history", "ls", "--builder", "orbstack"], text=True)
assert not any("running" in line.lower() for line in history.splitlines())
assert any(build_id in line and "completed" in line.lower() for line in history.splitlines())
(evidence / "cache-selection.json").write_text(json.dumps(row, indent=2) + "\n")
space = {"hostBeforeKiB": available_kib(), "directoryReductionKiB": 0, "selectedCacheReportedSize": row["Size"]}
with (evidence / "cache-prune.log").open("x") as output:
    subprocess.run(
        [*docker, "prune", "--builder", "orbstack", "--force", "--filter", f"id={cache_id}"],
        check=True, stdout=output,
    )
assert cache_rows() == []
space["hostAfterKiB"] = available_kib()
space["hostFreeDeltaKiB"] = space["hostAfterKiB"] - space["hostBeforeKiB"]
(evidence / "cache-space.json").write_text(json.dumps(space, indent=2) + "\n")
with (evidence / "exit-codes.tsv").open("a") as output:
    output.write("exact-own-build-cache-cleanup\t0\n")
print(json.dumps(space))
