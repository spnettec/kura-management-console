import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,'/opt/eclipse/kura/bin')
from kura_key_service import Manager

manager=Manager()
fixture=json.load(sys.stdin)
root=Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == fixture['root']
web=Path('/opt/eclipse/kura/data').resolve(strict=True)

def stamp(path):
    return {'inode':path.stat().st_ino,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def unit(name,field):
    return subprocess.check_output(['systemctl','show','-P',field,name],text=True).strip()

def sender(operation):
    attempt=json.loads((web/'gateway-key-admissions'/operation/'intent.json').read_bytes())
    accepted=manager.sender_admissions.load(attempt['admissionId'])
    assert accepted['target']['operationId']==operation
    return accepted,stamp(manager.sender_admissions.directory/(attempt['admissionId']+'.json'))

def prepared(operation):
    _,history,response=manager.prepared_generation(operation)
    assert response['published'] is False
    root_dir=manager.state/'generations'/operation
    admission, sender_stamp=sender(operation)
    assert admission['state']=='TERMINAL'
    return {'id':operation,'admission':admission['admissionId'],'sender':sender_stamp,
            'ring':stamp(root_dir/'keyring'),'history':stamp(root_dir/'history.json'),
            'native':stamp(manager.operations/(operation+'.json')),
            'private':stamp(web/'gateway-key-generations'/(operation+'.json')),
            'backupSha256':history['backupSha256']}

ids=fixture['ids']
first=prepared(ids[0])
refused,refused_stamp=sender(ids[1])
assert refused['state']=='NOT_ADMITTED'
operation=ids[1]
manager.sender_admissions.require_no_native(operation)
assert not (manager.state/'generations'/operation).exists()
assert not (web/'gateway-key-generations'/(operation+'.json')).exists()
slot=web/'gateway-key-not-dispatched'/operation
receipt_path=slot/'receipt.json'
receipt=json.loads(receipt_path.read_bytes())
assert receipt['kind']=='GENERATION' and receipt['request']['operationId']==operation
assert receipt['request']['action']=='generation-prepare'
assert stamp(receipt_path)['sha256']==(slot/'complete').read_text().strip()
reported_refusal={'id':operation,'admission':refused['admissionId'],'state':refused['state'],
                  'native':False,'receipt':stamp(receipt_path),'sender':refused_stamp}

source=Path('/etc/kura/credentials')
assert not (source/'kura_encryption_keyring').exists()
assert not (source/'key-generations.json').exists()
main=int(unit('kura.service','MainPID'))
lease=Path('/run/kura-key-service/writers/lease.lock')
assert main>1 and os.readlink(f'/proc/{main}/fd/9')==str(lease)
first_outcome=manager.preparation_state(ids[0])['state']
result=dict(root=fixture['root'],boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            main=main,lease=lease.stat().st_ino,agentInvocation=unit('kura-management-agent-v2.service','InvocationID'),
            source={file:stamp(source/file) for file in ('kura_encryption_key','provisioned.json')},
            first=first,firstState=first_outcome,refused=reported_refusal,
            archiveKeys=sorted(manager.archives()['archived']))
if fixture['cancelled']:
    cancel=fixture['cancelled']['operationId']
    assert first_outcome=='CANCELLED'
    result['cancellation']={'id':cancel,'record':stamp(manager.operations/(cancel+'.json')),
                            'receipt':stamp(manager.state/'generations'/ids[0]/'cancellation.json')}
    assert manager.record(cancel)['response']==fixture['cancelled']
else:
    assert first_outcome=='PREPARED'
if len(ids)>2:
    result['next']=prepared(ids[2])
    assert manager.preparation_state(ids[2])['state']=='PREPARED'
print(json.dumps(result,sort_keys=True))
