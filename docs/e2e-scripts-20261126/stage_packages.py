"""Publish the selected gateway DEBs under immutable, content-addressed HTTP paths."""
import hashlib
from pathlib import Path
import os
import shutil
import sys
import tempfile


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def publish(source, packages):
    expected = digest(source)
    target = packages / (expected + ".deb")
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=packages) as staging:
            with source.open("rb") as data:
                shutil.copyfileobj(data, staging)
            staging.flush()
            if digest(Path(staging.name)) != expected:
                raise ValueError(f"source changed during staging: {source}")
            try:
                os.link(staging.name, target)
            except FileExistsError:
                pass  # Another invocation published the same digest. Verify its bytes below.
    if digest(target) != expected:
        raise ValueError(f"staged DEB does not match its digest: {target}")
    return expected


if __name__ == "__main__":
    root, core, agent = map(Path, sys.argv[1:])
    packages = root / "packages"
    packages.mkdir(exist_ok=True)
    print(publish(core, packages), publish(agent, packages))
