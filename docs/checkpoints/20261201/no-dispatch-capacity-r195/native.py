import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from uuid import UUID

sys.path.insert(0, '/opt/eclipse/kura/bin')
from kura_key_service import Manager

control = json.load(sys.stdin)
anchor = control['anchor']
root = Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == control['root']
manager = Manager()
web = Path('/opt/eclipse/kura/data').resolve(strict=True)

def stamp(path):
    state = path.lstat()
    assert stat.S_ISREG(state.st_mode) and state.st_nlink == 1
    return {'inode': state.st_ino, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'mode': state.st_mode & 0o777}

def unit(name, field):
    return subprocess.check_output(['systemctl','show','-P',field,name],text=True).strip()

anchor_path = web/'gateway-key-generations'/(anchor['id']+'.json')
anchor_stamp = stamp(anchor_path)
assert anchor_stamp['inode'] == anchor['inode'] and anchor_stamp['sha256'] == anchor['sha256']
manager.sender_admissions.require_no_native(anchor['id'])
main = int(unit('kura.service','MainPID'))
lease = '/run/kura-key-service/writers/lease.lock'
assert main > 1 and os.readlink(f'/proc/{main}/fd/9') == lease

receipts = {}
archives = {}
data = web.stat()
for slot in sorted((web/'gateway-key-not-dispatched').glob('*')):
    identity = slot.name
    assert str(UUID(identity)) == identity
    assert slot.is_dir() and not slot.is_symlink() and slot.stat().st_uid == data.st_uid
    assert slot.stat().st_mode & 0o777 == 0o700
    f = slot/'receipt.json'
    marker = slot/'complete'
    receipt = json.loads(f.read_bytes())
    stamps = {name: stamp(slot/name) for name in ('receipt.json','complete')}
    assert stamps['receipt.json']['sha256'] == marker.read_text().strip()
    assert stamps['receipt.json']['mode'] == stamps['complete']['mode'] == 0o600
    assert receipt['kind'] in ('LEGACY','GENERATION') and receipt['dataDirectory'] == str(web)
    assert receipt['dataDevice'] == str(data.st_dev) and receipt['dataInode'] == str(data.st_ino)
    expected = {'schema':1,'action':'backup-create','operationId':identity,'operator':'admin'}
    if receipt['kind'] == 'GENERATION':
        expected['action']='generation-prepare'
        expected['expectedSource']=json.loads(anchor_path.read_bytes())['expectedSource']
        assert not (web/'gateway-key-generations'/(identity+'.json')).exists()
    assert receipt['request'] == expected
    receipts[identity] = {'kind':receipt['kind'], **stamps}
    assert not (web/'gateway-key-operations'/identity).exists()
    assert not (web/'gateway-key-admissions'/identity).exists()
    manager.sender_admissions.require_no_native(identity)
    archive_slot = slot/'archive.json'
    if archive_slot.exists():
        intent = json.loads(archive_slot.read_bytes())
        admission_id = intent['admissionId']
        loaded = manager.sender_admissions.load(admission_id)
        assert loaded['purpose'] == 'yofc.kura.sender-private-no-dispatch.v1'
        assert loaded['state'] == 'NOT_ADMITTED' and loaded['source'] == 'gwt'
        assert loaded['target']['operationId'] == identity and loaded['target']['action'] == 'backup-create'
        assert loaded['privateProof']['blockedIds'] == [identity]
        assert loaded['privateProof']['receiptSha256'] == stamps['receipt.json']['sha256']
        root_file = manager.sender_admissions.directory/(admission_id+'.json')
        archives[identity] = {'id': admission_id, 'local': stamp(archive_slot), 'root': stamp(root_file),
                              'state': loaded['state'], 'purpose': loaded['purpose']}

if control['unrecorded']:
    identity = control['unrecorded']
    manager.sender_admissions.require_no_native(identity)
    assert identity not in receipts
    assert not (web/'gateway-key-operations'/identity).exists()
    assert not (web/'gateway-key-admissions'/identity).exists()

source = Path('/etc/kura/credentials')
credentials = {name:stamp(source/name) for name in ('kura_encryption_key','provisioned.json')}
assert not (source/'key-generations.json').exists()
operations = {path.name:stamp(path) for path in sorted(manager.operations.glob('*.json'))}
sender_ids = sorted(path.stem for path in manager.sender_admissions.directory.glob('*.json'))
assert sender_ids == sorted(row['id'] for row in archives.values())
result = dict(root=control['root'], boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
              main=main, leaseInode=Path(lease).stat().st_ino,
              dataRoot=f'{data.st_dev}:{data.st_ino}', agentInvocation=unit('kura-management-agent-v2.service','InvocationID'),
              anchor=anchor_stamp, credentials=credentials, operations=operations, senderIds=sender_ids,
              receipts=receipts, archives=archives, active=len(receipts)-len(archives),
              unrecorded=control['unrecorded'])
print(json.dumps(result,sort_keys=True))
