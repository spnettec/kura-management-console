#!/usr/bin/env python3
# SPDX-License-Identifier: EPL-2.0
"""Build a self-contained, content-addressed console for the OSGi UI project."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def build(output: Path):
    package = json.loads((ROOT / 'package.json').read_text())
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        dist = Path(temporary) / "www"
        subprocess.run([ROOT / "node_modules/.bin/vite", "build", "embedded", "--base=/console/",
                        "--outDir=" + str(dist)], check=True, cwd=ROOT)
        files = {}
        for entry in sorted(dist.rglob("*")):
            if entry.is_dir():
                continue
            name = entry.relative_to(dist).as_posix()
            if not re.fullmatch(r"index\.html|assets/[\w-]+\.(js|css)", name, re.ASCII):
                raise ValueError(f"Unsupported asset {name}")
            files[name] = entry.read_bytes()
        manifest = {"version": package["version"], "base": "/console/", "format": 1,
                    "sha256": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
        files["manifest.json"] = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        jar = Path(temporary) / "embedded.zip"
        with zipfile.ZipFile(jar, "w") as target:
            for name, data in files.items():
                target.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
        digest = hashlib.sha256(jar.read_bytes()).hexdigest()
        name = f"yofc-console-{package['version']}-{digest[:16]}.zip"
        jar.replace(output / name)
        (output / (name + '.sha256')).write_text(f"{digest}  {name}\n")
        print(f"Embedded console {name} (SHA-256 {digest})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "dist-embedded")
    build(parser.parse_args().out.resolve())
