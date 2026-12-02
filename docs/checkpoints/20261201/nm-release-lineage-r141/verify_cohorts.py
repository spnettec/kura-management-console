"""Verify each shipped cohort against files in its own Debian archive."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile

def inspect(path, expected_files=None):
    hashes, manifests, metadata = {}, {}, {}
    with subprocess.Popen(['ar', '-p', path, 'data.tar.gz'], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode='r|gz') as tar:
            for member in tar:
                if not member.isfile():
                    continue
                name = PurePosixPath(member.name)
                metadata[name] = (member.uid, member.gid, member.mode)
                if name in hashes:
                    raise ValueError(f'duplicate member {name}')
                stream = tar.extractfile(member)
                if name.name in ('cohort.json', 'manifest.json'):
                    data = stream.read()
                    manifests[name] = json.loads(data)
                    hashes[name] = hashlib.sha256(data).hexdigest()
                else:
                    hashes[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
        proc.stdout.read()
        if proc.wait():
            raise RuntimeError(f'unreadable Debian package {path}')
    home, = [p.parent.parent for p in hashes if str(p).endswith('/install/kura.service')]
    units = home / 'install'
    count = 0

    def check(name, expected):
        nonlocal count
        if hashes.get(name) != expected:
            raise ValueError(f'{path.name}: digest does not match {name}')
        if expected_files is not None:
            expected_files[name] = (expected, *metadata[name])
        count += 1

    if len(manifests) != 21:
        raise ValueError(f'{path.name}: expected 21 manifests')
    for name, obj in manifests.items():
        if 'mainUnitSha256' in obj:
            base = name.parent
            check(units/'kura.service', obj['mainUnitSha256'])
        else:
            base = home
        for rel, value in obj['files'].items():
            target = base/rel
            if name == home/'libexec/firewall-publish/cohort.json' and rel == 'worker':
                target = PurePosixPath('usr/libexec/kura-firewall-publish/worker')
            check(target, value)
        if name.name == 'manifest.json':
            for rel, value in obj['units'].items():
                check(units/rel, value)
            generation = obj['generation']
            for rel, value in generation['files'].items():
                check(home/rel, value)
            check(units/'kura.service', generation['unitSha256'])
            for role, rel in generation['readers'].items():
                if rel not in generation['files'] and rel not in obj['files']:
                    raise ValueError(f'{role} reader {rel} has no recorded digest')
    if expected_files is not None:
        for name in hashes:
            if name in manifests or name.suffix == '.jar' or name.parent == PurePosixPath('usr/lib/systemd/system'):
                expected_files[name] = (hashes[name], *metadata[name])
    return len(manifests), count

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packages', nargs='+', type=Path)
    for package in parser.parse_args().packages:
        manifests, checks = inspect(package)
        print(f'{package.name}\tmanifests={manifests}\tdigestChecks={checks}')
