import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

sys.path.insert(0, '/opt/eclipse/kura/bin')
from kura_key_service import Manager

expected = json.load(sys.stdin)
root = Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == expected['root']
data_dir = Path('/opt/eclipse/kura/data').resolve(strict=True)
data = data_dir.stat()
manager = Manager()


def stamp(path):
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    return {'inode':info.st_ino,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'mode':info.st_mode & 0o777}


def measure_slots(slot):
    return {file.name:stamp(file) for file in sorted(slot.iterdir())}


def unit(name, field):
    return subprocess.check_output(['systemctl','show','-P',field,name],text=True).strip()


receipts = {}
for slot in sorted((data_dir/'gateway-key-not-dispatched').iterdir()):
    assert slot.name in expected['fixture']['receipts']
    assert {file.name for file in slot.iterdir()} == {'receipt.json','complete'}
    metadata = json.loads((slot/'receipt.json').read_bytes())
    assert metadata['kind'] == 'LEGACY'
    assert metadata['dataDirectory'] == str(data_dir) and metadata['dataInode'] == str(data.st_ino)
    assert metadata['dataDevice'] == str(data.st_dev)
    assert metadata['request'] == {'schema':1,'action':'backup-create','operationId':slot.name,'operator':'admin'}
    files = measure_slots(slot)
    assert files['receipt.json']['sha256'] == expected['fixture']['receipts'][slot.name]
    assert files['receipt.json']['sha256'] == (slot/'complete').read_text().strip()
    manager.sender_admissions.require_no_native(slot.name)
    receipts[slot.name] = files
assert len(receipts)==64

anchor = expected['anchor']
anchor_file = data_dir/'gateway-key-generations'/(anchor['id']+'.json')
anchor_stamp = stamp(anchor_file)
assert anchor_stamp['sha256']==anchor['sha256'] and anchor_stamp['inode']==anchor['inode']
manager.sender_admissions.require_no_native(anchor['id'])

original_root = {}
for row in expected['root_fill']:
    identity = row['admissionId']
    accepted = manager.sender_admissions.load(identity)
    assert accepted['source']=='local-admin' and accepted['state']=='NOT_ADMITTED'
    assert accepted['target']['operationId']==row['operationId'] and accepted['target']['action']=='backup-create'
    manager.sender_admissions.require_no_native(row['operationId'])
    original_root[identity] = stamp(manager.sender_admissions.directory/(identity+'.json'))
assert len(original_root)==256
control=expected['root_control']
assert control['response']['error']=='CAPACITY'
assert manager.sender_admissions.load(control['admissionId']) is None
manager.sender_admissions.require_no_native(control['operationId'])

def attempt(operation, kind, target, *, accepted):
    slot=data_dir/'gateway-key-admissions'/operation
    original=json.loads((slot/'intent.json').read_bytes())
    files=measure_slots(slot)
    assert files['intent.json']['sha256']==(slot/'complete').read_text().strip()
    assert original['kind']==kind and original['nativeOperationId']==operation
    assert original['request']['action']==target and original['request']['operator']=='admin'
    assert 'passphrase' not in original['request']
    assert not (data_dir/'gateway-key-operations'/operation).exists()
    assert not (data_dir/'gateway-key-generations'/(operation+'.json')).exists()
    assert not (data_dir/'gateway-key-not-dispatched'/operation).exists()
    manager.sender_admissions.require_no_native(operation)
    admission=original['admissionId']
    native=manager.sender_admissions.load(admission)
    result={'id':operation,'admission':admission,'kind':kind,'nativeOperation':False,'privateFiles':files}
    if accepted:
        assert native is not None and native['source']=='gwt' and native['state']=='NOT_ADMITTED'
        assert native['target']['operationId']==operation and native['target']['action']==target
        closed=json.loads((slot/'closed.json').read_bytes())
        assert closed['files']=={} and closed['admissionId']==admission
        assert closed['nativeOperationId']==operation and closed['namespaceSha256']==native['namespaceSha256']
        result.update(state=native['state'],root=stamp(manager.sender_admissions.directory/(admission+'.json')))
    else:
        assert native is None and 'closed.json' not in files
        result.update(state='ORIGINAL_ROOT_RESERVATION_ABSENT')
    return result

old=attempt(expected['old'],'LEGACY','backup-create',accepted=False)
probe=attempt(expected['probe'],'GENERATION','generation-prepare',accepted=True) if expected['probe'] else None
inventory=manager.archives()
actual_native=sorted(path.stem for path in manager.sender_admissions.directory.glob('*.json'))
assert set(actual_native)==set(original_root)|({probe['admission']} if probe else set())
assert set(inventory['archived'])<= {('sender-admissions',identity) for identity in original_root}
assert not list(manager.operations.glob('*.json'))
for folder in ('generations','handoffs','startups'):
    assert not list((manager.state/folder).glob('*'))
main=int(unit('kura.service','MainPID'))
lease=Path('/run/kura-key-service/writers/lease.lock')
assert main>1 and os.readlink(f'/proc/{main}/fd/9')==str(lease)
credentials=Path('/etc/kura/credentials')
assert not (credentials/'kura_encryption_keyring').exists()
print(json.dumps({'root':expected['root'],'dataRoot':f'{data.st_dev}:{data.st_ino}',
    'boot':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'main':main,
    'lease':lease.stat().st_ino,'agentInvocation':unit('kura-management-agent-v2.service','InvocationID'),
    'credentials':{name:stamp(credentials/name) for name in ('kura_encryption_key','provisioned.json')},
    'anchor':anchor_stamp,'gwtActiveNoDispatch':len(receipts),'gwtFixtures':receipts,'originalRoot':original_root,
    'rootPhysical':len(actual_native),'rootActive':manager.active_records('sender-admissions',actual_native,inventory=inventory),
    'archiveKeys':sorted(inventory['archived']),'nativeOperations':0,'old':old,'probe':probe},sort_keys=True))
