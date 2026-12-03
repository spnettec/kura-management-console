import hashlib
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

root = Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == sys.argv[1]
web = Path('/opt/eclipse/kura/data').resolve(strict=True)
identity = web.stat()
journal = web/'gateway-key-not-dispatched'
journal.mkdir(mode=0o700)
os.chown(journal, identity.st_uid, identity.st_gid)


def write(filename, payload):
    with os.fdopen(os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'wb') as stream:
        os.fchown(stream.fileno(), identity.st_uid, identity.st_gid)
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def sync_dir(directory):
    descriptor = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


receipts = {}
for index in range(64):
    operation = str(uuid4())
    slot = journal/operation
    slot.mkdir(mode=0o700)
    os.chown(slot, identity.st_uid, identity.st_gid)
    request = {'schema':1,'action':'backup-create','operationId':operation,'operator':'admin'}
    metadata = {'schema':'yofc.kura.gateway-key.no-dispatch.v1','kind':'LEGACY','dataDirectory':str(web),
                'dataDevice':str(identity.st_dev),'dataInode':str(identity.st_ino),'request':request}
    raw = json.dumps(metadata,separators=(',',':')).encode()
    digest = hashlib.sha256(raw).hexdigest()
    write(slot/'receipt.json',raw)
    write(slot/'complete',(digest+'\n').encode())
    sync_dir(slot)
    receipts[operation] = digest
sync_dir(journal)
sync_dir(web)
print(json.dumps({'site':sys.argv[1],'count':len(receipts),'modeledMetadata':True,'receipts':receipts},sort_keys=True))
