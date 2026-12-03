"""Check the exact installed successor packages without re-testing original packages."""
import hashlib
from pathlib import Path
import subprocess
import tarfile


filters = Path('/etc/dpkg/dpkg.cfg.d/docker').read_text().splitlines()
assert 'path-exclude /usr/share/doc/*' in filters
for name in ('agent', 'observer'):
    deb = Path(f'{name}.deb')
    assert deb.is_file()
    process = subprocess.Popen(['dpkg-deb', '--fsys-tarfile', str(deb)], stdout=subprocess.PIPE)
    count = 0
    with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
        for row in archive:
            if row.isdir():
                continue
            path = Path('/') / row.name
            if path.is_relative_to('/usr/share/doc') and path.name != 'copyright' and not path.exists():
                print(name, 'dpkg-doc-excluded', path, sep='\t')
                continue
            if row.issym():
                assert path.readlink() == Path(row.linkname), path
            else:
                assert row.isfile() and path.is_file() and not path.is_symlink(), path
                packaged = hashlib.file_digest(archive.extractfile(row), 'sha256').hexdigest()
                with path.open('rb') as installed:
                    assert packaged == hashlib.file_digest(installed, 'sha256').hexdigest(), path
                print(name, packaged, path, sep='\t')
            count += 1
    assert process.wait() == 0 and count > 0
    print(name, 'total', count, sep='\t')
