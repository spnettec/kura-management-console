import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import uuid

phase = sys.argv[1]
root = Path('/srv/yofc-r138')
assert Path('/etc/hostname').read_text().strip() == 'yofc-nm-framework-r138-20261203'
assert (Path('/').stat().st_dev, Path('/').stat().st_ino) == (191, 11705118)
state = root / 'framework-test.json'
frame = Path('/opt/eclipse/kura/framework')
names = ['firewall-owner-agent', 'network-owner-agent']
def fingerprint(path):
    s = path.lstat()
    return dict(inode=s.st_ino, dev=s.st_dev, ctime=s.st_ctime_ns, uid=s.st_uid, gid=s.st_gid,
                mode=stat.S_IMODE(s.st_mode), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def observation(directory):
    return dict(inode=directory.stat().st_ino, dev=directory.stat().st_dev,
                markers={name: fingerprint(directory / name) for name in names})

if phase == 'prepare':
    assert not state.exists() and not any((frame / name).exists() for name in names)
    tag = str(uuid.uuid4())
    for name in names:
        fd = os.open(frame / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(f'R138 package preservation fixture {tag} {name}\n'.encode())
    with (frame / 'r138-predecessor-only').open('x') as f:
        f.write(tag)
    data = dict(fixture=tag, framework=observation(frame))
    with state.open('x') as f:
        json.dump(data, f)
elif phase == 'parked':
    data = json.loads(state.read_bytes())
    parked = Path('/opt/eclipse/.kura-preserve/.old-home/framework')
    assert observation(parked) == data['framework']
    assert not any((frame / name).exists() for name in names)
    assert (parked / 'r138-predecessor-only').read_text() == data['fixture']
elif phase == 'final':
    data = json.loads(state.read_bytes())
    assert observation(frame) == data['framework']
    assert not (frame / 'r138-predecessor-only').exists()
    assert not Path('/opt/eclipse/.kura-preserve').exists()
    assert not list(frame.resolve().parents[1].glob('.kura-preserve.retired.*'))
    assert (frame / 'config.ini').is_file()
else:
    raise ValueError(phase)
print(phase, json.dumps(data, sort_keys=True))
