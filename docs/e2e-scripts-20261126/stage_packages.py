"""Publish the selected gateway DEBs under immutable, content-addressed HTTP paths."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import os
import shutil
import tempfile


PACKAGE_KEYS = ('core', 'agent', 'networking', 'gwt', 'deployment', 'wires')


def manifest_hashes(manifest):
    if not isinstance(manifest, dict):
        raise ValueError('release manifest must be an object')
    if manifest.get('failed', 0) != 0:
        raise ValueError('cannot use a failed build')
    hashes = []
    for key in PACKAGE_KEYS:
        item = manifest.get(key)
        if not isinstance(item, dict) or not re.fullmatch('[a-f0-9]{64}', str(item.get('sha256', ''))):
            raise ValueError(f'missing or invalid {key} package digest')
        if not isinstance(item.get('deb'), str) or not item['deb'] or not re.fullmatch('[a-f0-9]{40}', str(item.get('revision', ''))):
            raise ValueError(f'missing {key} package path or Git commit')
        hashes.append(item['sha256'])
    return hashes


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def publish(source, packages, pinned=None):
    expected = digest(source)
    if pinned is not None and expected != pinned:
        raise ValueError(f'package differs from release manifest: {source}')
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('pair', nargs='*', type=Path)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--snapshot', type=Path)
    args = parser.parse_args()
    packages = args.root / "packages"
    packages.mkdir(exist_ok=True)
    if args.manifest and not args.pair:
        manifest = json.loads(args.manifest.read_text())
        hashes = manifest_hashes(manifest)
        for key, sha in zip(PACKAGE_KEYS, hashes):
            source = (args.manifest.parent / manifest[key]['deb']).resolve()
            publish(source, packages, sha)
            manifest[key]['deb'] = str(source)
        if args.snapshot:
            manifest['consoleEvidenceVersion'] = 1
            with args.snapshot.open('x') as out:
                json.dump(manifest, out, indent=2)
                out.write('\n')
        print(*hashes)
    elif not args.manifest and not args.snapshot and len(args.pair) == 2:
        print(*(publish(path, packages) for path in args.pair))
    else:
        parser.error('supply a six-package manifest or the Core and Agent DEBs')
