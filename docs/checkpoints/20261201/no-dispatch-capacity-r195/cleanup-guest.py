import hashlib
import os
from pathlib import Path
import subprocess
import sys

root = Path('/srv/yofc-r195')
state = subprocess.check_output(['systemctl', 'show', '-p', 'ActiveState', '--value', 'r195-packages.service'],text=True).strip()
assert state == 'inactive'
assert not subprocess.check_output(['dpkg','--audit'],text=True).strip()
entries = []
for row in sys.stdin:
    sha, relative = row.strip().split(maxsplit=1)
    file = root / relative
    assert file.resolve() == file and file.parent in (root/'packages', root/'cockpit-full-deps')
    assert file.suffix == '.deb' and file.is_file(), file
    with file.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest() == sha, file
    entries.append(file)
for process in Path('/proc').iterdir():
    if not process.name.isdecimal():
        continue
    try:
        opened = list((process/'fd').iterdir())
    except FileNotFoundError:
        continue
    for fd in opened:
        try:
            target = Path(os.readlink(fd))
        except FileNotFoundError:
            continue
        assert target not in entries, (process.name, target)

def size():
    return int(subprocess.check_output(['du','-sk',str(root)], text=True).split()[0])

assert subprocess.check_output(["systemctl","show","--value","-p","ActiveState","kura.service"],text=True).strip()=="active"
before = size()
for path in entries:
    path.unlink()
print('verified_duplicate_debs', len(entries), sep='\t')
print('isolated_staging_reduction_KiB', before-size(), sep='\t')
