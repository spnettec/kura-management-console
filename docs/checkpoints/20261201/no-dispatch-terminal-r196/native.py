import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

sys.path.insert(0,'/opt/eclipse/kura/bin')
from kura_key_service import Manager

input_data = json.load(sys.stdin)
root = Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == input_data['root']
web = Path('/opt/eclipse/kura/data').resolve(strict=True)
data = web.stat()
manager = Manager()


def stamp(path):
    f = path.lstat()
    assert stat.S_ISREG(f.st_mode) and f.st_nlink == 1
    return {'inode':f.st_ino,'digest':hashlib.sha256(path.read_bytes()).hexdigest(),'mode':f.st_mode & 0o777}


def unit(name, field):
    return subprocess.check_output(['systemctl','show','-P',field,name],text=True).strip()


seeded = input_data['fixture']['receipts']
receipts = {}
for slot in sorted((web/'gateway-key-not-dispatched').iterdir()):
    assert slot.name in seeded
    assert {name.name for name in slot.iterdir()} == {'receipt.json','complete'}
    metadata = json.loads((slot/'receipt.json').read_bytes())
    assert metadata['kind'] == 'LEGACY' and metadata['request']['operationId'] == slot.name
    assert metadata['dataDirectory'] == str(web) and metadata['dataInode'] == str(data.st_ino)
    stamps = {name:stamp(slot/name) for name in ('receipt.json','complete')}
    assert stamps['receipt.json']['digest'] == seeded[slot.name] == (slot/'complete').read_text().strip()
    manager.sender_admissions.require_no_native(slot.name)
    receipts[slot.name] = stamps
assert len(receipts) == 64

anchor = input_data['anchor']
anchor_stamp = stamp(web/'gateway-key-generations'/(anchor['id']+'.json'))
assert anchor_stamp['digest'] == anchor['sha256'] and anchor_stamp['inode'] == anchor['inode']
manager.sender_admissions.require_no_native(anchor['id'])
operations = {path.name:stamp(path) for path in sorted(manager.operations.glob('*.json'))}
assert not operations
sender_ids = sorted(path.stem for path in manager.sender_admissions.directory.glob('*.json'))
original = input_data['operation']
report = None
if original:
    manager.sender_admissions.require_no_native(original)
    assert not (web/'gateway-key-operations'/original).exists()
    assert not (web/'gateway-key-not-dispatched'/original).exists()
    local = web/'gateway-key-admissions'/original
    complete = (local/'complete').read_text().strip()
    intent_file = local/'intent.json'
    intent = json.loads(intent_file.read_bytes())
    assert complete == stamp(intent_file)['digest']
    assert intent['nativeOperationId'] == original and intent['kind'] == 'LEGACY'
    proof = json.loads((local/'closed.json').read_bytes())
    assert proof['nativeOperationId'] == original and proof['files'] == {}
    assert proof['admissionId'] == intent['admissionId']
    admission = manager.sender_admissions.load(intent['admissionId'])
    assert admission['state'] == 'NOT_ADMITTED' and admission['source'] == 'gwt'
    assert admission['target']['operationId'] == original and admission['target']['action'] == 'backup-create'
    assert proof['namespaceSha256'] == admission['namespaceSha256']
    assert sender_ids == [intent['admissionId']]
    active = manager.active_records('sender-admissions',sender_ids)
    assert active in (0,1)
    report = {'operation':original,'admission':intent['admissionId'],'state':admission['state'],
              'senderActive':active,'archiveKeys':sorted(manager.archives()['archived']),
              'target':admission['target']['action'],'owningIntent':False,
              'local':{name:stamp(local/name) for name in ('closed.json','intent.json','namespace.json','complete')},
              'root':stamp(manager.sender_admissions.directory/(intent['admissionId']+'.json'))}
else:
    assert not sender_ids

current = int(unit('kura.service','MainPID'))
lease = '/run/kura-key-service/writers/lease.lock'
assert current > 1 and os.readlink(f'/proc/{current}/fd/9') == lease
credentials = Path('/etc/kura/credentials')
print(json.dumps(dict(root=input_data['root'], data=f'{data.st_dev}:{data.st_ino}',
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
    main=current, leaseInode=Path(lease).stat().st_ino, sender=unit('kura-management-agent-v2.service','InvocationID'),
    key=stamp(credentials/'kura_encryption_key'), provisioned=stamp(credentials/'provisioned.json'),
    receipts=receipts, noNativeOperations=True, anchor=anchor_stamp, original=report), sort_keys=True))
