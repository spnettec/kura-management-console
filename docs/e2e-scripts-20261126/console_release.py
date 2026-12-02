"""Pin a local ARM64 console image and match both ends of a deployment to its container."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w") as tmp:
        json.dump(value, tmp, indent=2)
        tmp.write("\n")
        tmp.flush()
        try:
            os.link(tmp.name, path)
        except FileExistsError:
            if read(path) != value:
                raise ValueError(f"conflicting original receipt: {path.name}")


def release(value):
    if not isinstance(value, dict) or not all(
        isinstance(value.get(key), str) and re.fullmatch(pattern, value[key])
        for key, pattern in (("image", r"sha256:[0-9a-f]{64}"), ("revision", r"[0-9a-f]{40}"))
    ):
        raise ValueError("console release requires an immutable image ID and a full Git revision")
    return {key: value[key] for key in ("image", "revision")}


def inspect(kind, name, fields):
    output = subprocess.check_output(
        ["docker", "--context", "orbstack", kind, "inspect", "--format", "\t".join(fields), name],
        text=True,
    )
    return output.rstrip("\n").split("\t")


def image_identity(reference):
    image, platform, revision = inspect("image", reference, [
        "{{.Id}}", "{{.Os}}/{{.Architecture}}", '{{index .Config.Labels "org.opencontainers.image.revision"}}',
    ])
    if platform != "linux/arm64":
        raise ValueError(f"unexpected console platform: {platform}")
    return release({"image": image, "revision": revision})


def pin(root, manifest, reference):
    expected = release(manifest["console"]) if "console" in manifest else None
    selected = reference or (expected["image"] if expected else "yofc-management-console:latest")
    pin_path = root / "console-release.json"
    if pin_path.exists():
        selected = release(read(pin_path))["image"]
    actual = image_identity(selected)
    if expected and expected != actual:
        raise ValueError("local console image differs from the release manifest")
    save(root / "console-release.json", actual)
    return actual


def capture(root, phase, container):
    expected = release(read(root / "console-release.json"))
    cid, image, status = inspect("container", container, ["{{.Id}}", "{{.Image}}", "{{.State.Status}}"])
    if status != "running" or image != expected["image"] or not re.fullmatch(r"[0-9a-f]{64}", cid):
        raise ValueError("console container is stopped or running a different image")
    actual = image_identity(image)
    if actual != expected:
        raise ValueError("running console revision differs from the release pin")
    receipt = {**actual, "container": cid}
    if phase == "final" and read(root / "console-started.json") != receipt:
        raise ValueError("console container changed since setup")
    save(root / f"console-{phase}.json", receipt)
    return actual


def audit(root, steps, manifest):
    files = [root / f"console-{phase}.json" for phase in ("release", "started", "final")]
    markers = [row for row in steps if len(row) == 4 and "consoleImage=" in row[3]]
    snapshot_path = root / "gateway-manifest.json"
    snapshot = read(snapshot_path) if snapshot_path.is_file() else {}
    version = snapshot.get("consoleEvidenceVersion") if isinstance(snapshot, dict) else None
    if version is not None and (type(version) is not int or version != 1):
        raise ValueError("unsupported console evidence version")
    if version is None and not markers and not any(path.exists() for path in files):
        return None  # Historical runs predate the image receipt.
    expected = release(read(files[0]))
    started, final = (read(path) for path in files[1:])
    if (not isinstance(started, dict) or not isinstance(started.get("container"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", started["container"])
            or release(started) != expected or final != started):
        raise ValueError("console setup and final container receipts disagree")
    if not isinstance(snapshot, dict) or not snapshot_path.is_file():
        raise ValueError("missing original gateway manifest")
    for item in (snapshot, manifest):
        if item is not None and "console" in item and release(item["console"]) != expected:
            raise ValueError("archived console image or revision differs from the supplied release")
    for step in ("console", "verify"):
        rows = [row[3].split() for row in steps if len(row) == 4 and row[1:3] == ["OK", step]]
        if len(rows) != 1 or [f for f in rows[0] if f.startswith("consoleImage=")] != ["consoleImage=" + expected["image"]]:
            raise ValueError(f"missing or conflicting console image in {step} step")
    return expected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("phase", choices=("pin", "started", "final"))
    parser.add_argument("source", help="gateway manifest for pin, otherwise the Compose container")
    args = parser.parse_args()
    try:
        if args.phase == "pin":
            receipt = pin(args.root, read(Path(args.source)), os.environ.get("E2E_CONSOLE_IMAGE"))
        else:
            receipt = capture(args.root, args.phase, args.source)
        print(receipt["image"])
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + "\n")
