import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,'/opt/eclipse/kura/bin')
from kura_key_service import Failure, Manager

manager = Manager()
input_data=json.load(sys.stdin)
root=Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == input_data['root']
web=Path('/opt/eclipse/kura/data').resolve(strict=True)

def stamp(filename):
    return {'inode':filename.stat().st_ino,'sha256':hashlib.sha256(filename.read_bytes()).hexdigest()}

rows={}
for expected in ('prepared','blocked'):
    identity=input_data[expected]
    admission_dir=web/'gateway-key-admissions'/identity
    attempt=json.loads((admission_dir/'intent.json').read_bytes())
    root_row=manager.sender_admissions.load(attempt['admissionId'])
    result=manager.record(identity)
    if expected=='blocked':
        manager.sender_admissions.require_no_native(identity)
        assert root_row['state']=='INTAKE' and result is None
    else:
        assert root_row['state']=='TERMINAL' and result['state']=='SUCCEEDED'
        manager.prepared_generation(identity)
    rows[expected]={'id':identity,'admission':root_row['admissionId'],'senderState':root_row['state'],
        'nativeState':result['state'] if result else None,
        'originalSenderStamp':stamp(manager.sender_admissions.directory/(root_row['admissionId']+'.json')),
        'privateIntentStamp':stamp(web/'gateway-key-generations'/(identity+'.json'))}
try:
    manager.require_closed_preparations()
except Failure as failure:
    assert failure.reason=='PREPARATION_PENDING'
    reason=failure.reason
else:
    raise AssertionError('The original preparation should still be open')
main=int(subprocess.check_output(['systemctl','show','-P','MainPID','kura.service'],text=True).strip())
assert main>1 and os.readlink(f'/proc/{main}/fd/9')=='/run/kura-key-service/writers/lease.lock'
print(json.dumps({'root':input_data['root'],'main':main,'preflightReason':reason,'observed':rows,
                  'boot':Path('/proc/sys/kernel/random/boot_id').read_text().strip()},sort_keys=True))
