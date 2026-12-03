import hashlib
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

assert f'{Path("/").stat().st_dev}:{Path("/").stat().st_ino}' == sys.argv[1]
data = Path('/opt/eclipse/kura/data')
identity = data.stat()
root = data / 'gateway-key-generations'
root.mkdir(mode=0o700)
os.chown(root, identity.st_uid, identity.st_gid)
operation = str(uuid4())
file = root / (operation + '.json')
key_hash = hashlib.sha256(Path('/etc/kura/credentials/kura_encryption_key').read_bytes()).hexdigest()
metadata = {'schema': 1, 'operationId': operation, 'action': 'generation-prepare',
            'operator': 'admin', 'expectedSource': {'keySha256': key_hash, 'ringSha256': None}}
with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'w') as stream:
    os.fchown(stream.fileno(), identity.st_uid, identity.st_gid)
    json.dump(metadata, stream, separators=(',', ':'))
    stream.flush()
    os.fsync(stream.fileno())
for directory in (root, data):
    descriptor = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
print(json.dumps({'id': operation, 'model': 'local generation intent before Root dispatch',
                  'inode': file.stat().st_ino, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}))
