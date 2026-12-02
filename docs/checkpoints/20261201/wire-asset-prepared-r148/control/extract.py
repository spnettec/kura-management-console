"""Extract formal OSGi payloads, retaining the Debian member path and digest."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile

out = Path(sys.argv[1])
out.mkdir()
for role, deb in zip(('core', 'wires', 'opcua')[:len(sys.argv)-2], map(Path, sys.argv[2:]), strict=True):
    with deb.open('rb') as f:
        print('DEB', role, deb.name, hashlib.file_digest(f, 'sha256').hexdigest(), sep='\t')
    with subprocess.Popen(['ar', '-p', deb, 'data.tar.gz'], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode='r|gz') as tar:
            for item in tar:
                path = Path(item.name)
                if not item.isfile() or path.suffix != '.jar' or not {'plugins','siblings'}.intersection(path.parts):
                    continue
                if path.is_absolute() or '..' in path.parts:
                    raise ValueError(path)
                dest = out/role/path
                dest.parent.mkdir(parents=True, exist_ok=True)
                data = tar.extractfile(item).read()
                with dest.open('xb') as f:
                    f.write(data)
                print('JAR', role, path, hashlib.sha256(data).hexdigest(), sep='\t')
        proc.stdout.read()
        if proc.wait() != 0:
            raise RuntimeError(deb)
