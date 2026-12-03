import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

sys.path.insert(0,'/opt/eclipse/kura/bin')
from kura_key_service import Manager

scene=json.load(sys.stdin)
manager=Manager()
st=Path('/').stat()
assert f'{st.st_dev}:{st.st_ino}'==scene['root']
web=Path('/opt/eclipse/kura/data').resolve(strict=True)
archive=manager.archives()
records=manager.preparation_records()

def stamp(path):
    info=path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
    return {'inode':info.st_ino,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def original_sender(operation):
    slot=web/'gateway-key-admissions'/operation
    attempt=json.loads((slot/'intent.json').read_bytes())
    assert attempt['nativeOperationId']==operation and attempt['kind']=='GENERATION'
    assert stamp(slot/'intent.json')['sha256']==(slot/'complete').read_text().strip()
    identity=attempt['admissionId']
    admission=manager.sender_admissions.load(identity)
    assert admission['target']['operationId']==operation and admission['target']['action']=='generation-prepare'
    return admission,slot,manager.sender_admissions.directory/(identity+'.json')

def stamps(names):
    return {name.name:stamp(name) for name in names}

private=sorted((web/'gateway-key-generations').glob('*.json'))
assert {p.stem for p in private}=={row['request']['preparationId'] for row in scene['cancellations']}
assert all(row['request']['action']=='generation-cancel' for row in scene['cancellations'])
prepared={}
for row in scene['cancellations']:
    cancel=row['result']
    assert cancel['state']=='SUCCEEDED' and cancel['historyRetained'] and not cancel['credentialsChanged']
    operation=cancel['preparationId']
    direct=manager.preparation_state(operation,records)
    assert direct['state']=='CANCELLED' and direct['cancellationId']==cancel['operationId']
    assert direct['cancellationSha256']==cancel['cancellationSha256']
    _,historical,response=manager.prepared_generation(operation)
    assert response['published'] is False
    assert response['historySha256']==cancel['historySha256'] and historical['generation']['ringSha256']==cancel['ringSha256']
    assert manager.record(cancel['operationId'])['response']==cancel
    native=manager.state/'generations'/operation
    admission,slot,sender=original_sender(operation)
    assert admission['state']=='TERMINAL'
    prepared[operation]={'cancelId':cancel['operationId'],'admissionId':admission['admissionId'],
                         'sender':stamp(sender),'senderPrivate':stamps(sorted(slot.iterdir())),
                         'native':stamp(manager.operations/(operation+'.json')),
                         'nativeCancel':stamp(manager.operations/(cancel['operationId']+'.json')),
                         'preparedFiles':stamps(sorted(native.iterdir())),
                         'gwtIntent':stamp(web/'gateway-key-generations'/(operation+'.json')),
                         'backupSha256':historical['backupSha256']}
assert len(prepared)==len(scene['cancellations'])
assert set(records)==set(prepared)|{row['cancelId'] for row in prepared.values()}
assert not (manager.state/'handoffs').exists() or not list((manager.state/'handoffs').glob('*.json'))

refused=None
if scene['refused']:
    operation=scene['refused']
    original,slot,signed=original_sender(operation)
    manager.sender_admissions.require_no_native(operation)
    assert not (manager.state/'generations'/operation).exists()
    assert not (web/'gateway-key-generations'/(operation+'.json')).exists()
    refused={'operationId':operation,'admissionId':original['admissionId'],'state':original['state'],
             'root':stamp(signed),'private':stamps(sorted(slot.iterdir())),'hasNativeRecord':False}
    deny=web/'gateway-key-not-dispatched'/operation
    if deny.exists():
        assert original['state']=='NOT_ADMITTED'
        receipt=json.loads((deny/'receipt.json').read_bytes())
        assert receipt['kind']=='GENERATION' and receipt['request']['operationId']==operation
        assert stamp(deny/'receipt.json')['sha256']==(deny/'complete').read_text().strip()
        refused['denial']=stamps(sorted(deny.iterdir()))
    else:
        assert original['state']=='RESERVED'

source=Path('/etc/kura/credentials')
for filename in ('kura_encryption_keyring','key-generations.json'):
    assert not (source/filename).exists()
unit=lambda service,field:subprocess.check_output(['systemctl','show','-P',field,service],text=True).strip()
main=int(unit('kura.service','MainPID'))
lease=Path('/run/kura-key-service/writers/lease.lock')
assert main>1 and os.readlink(f'/proc/{main}/fd/9')==str(lease)
archived=archive['archived']
archive_ids=sorted([identity for directory,identity in archived if directory=='operations'])
assert all(identity in prepared for identity in archive_ids)
root_admissions=sorted(p.stem for p in manager.sender_admissions.directory.glob('*.json'))
expected_admissions={p['admissionId'] for p in prepared.values()}|{row['dispatch'] for row in scene['cancellations']}
if refused:
    expected_admissions.add(refused['admissionId'])
assert set(root_admissions)==expected_admissions
print(json.dumps(dict(root=scene['root'],dataRoot=f'{web.stat().st_dev}:{web.stat().st_ino}',
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),main=main,leaseInode=lease.stat().st_ino,
    agentInvocation=unit('kura-management-agent-v2.service','InvocationID'),
    source=stamps([source/'kura_encryption_key',source/'provisioned.json']),prepared=prepared,
    physicalPrepared=len(prepared),gwtActive=len(prepared)-len(archive_ids),rootPhysicalOperations=len(records),
    rootActiveOperations=manager.active_records('operations',records,inventory=archive),
    rootPhysicalAdmissions=len(root_admissions),archivedOperations=archive_ids,refused=refused),sort_keys=True))
