import json
from pathlib import Path
import sys

sys.path.insert(0,'/opt/eclipse/kura/bin')
from kura_key_service_lifecycle import Lifecycle, Unresolved, check_sender_attempt

expected=json.load(sys.stdin)
root=Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}'==expected['root']
data=Path('/opt/eclipse/kura/data').resolve(strict=True)
lifecycle=Lifecycle()

def observe(identity):
    slot=data/'gateway-key-admissions'/identity
    attempt=json.loads((slot/'intent.json').read_bytes())
    namespace=json.loads((slot/'namespace.json').read_bytes())
    try:
        receipt=check_sender_attempt(lifecycle,attempt,namespace,'gwt',data.stat().st_uid)
    except Unresolved as failure:
        return {'nativeOperationId':identity,'admissionId':attempt['admissionId'],'state':'UNRESOLVED','reason':str(failure)}
    return {'nativeOperationId':identity,'admissionId':attempt['admissionId'],'state':receipt['state']}

old=observe(expected['old']['id'])
probe=observe(expected['probe']['id'])
assert old['state']=='UNRESOLVED' and old['admissionId']==expected['old']['admission']
assert old['reason']=='Sender reservation is missing; preserve its original attempt'
assert probe['state']=='NOT_ADMITTED' and probe['admissionId']==expected['probe']['admission']
print(json.dumps({'old':old,'probe':probe},sort_keys=True))
