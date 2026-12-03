import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, '/opt/eclipse/kura/bin')
from kura_key_service import Manager

original=json.load(sys.stdin)
ident=original['handoffId']
manager=Manager()
web=Path('/opt/eclipse/kura/data')
intent=json.loads((web/'gateway-key-admissions'/ident/'intent.json').read_bytes())
assert intent['nativeOperationId']==ident and intent['kind']=='HANDOFF'
admission=manager.sender_admissions.load(intent['admissionId'])
assert admission['state']=='NOT_ADMITTED' and admission['source']=='gwt'
assert admission['target']['operationId']==ident and admission['target']['directory']=='handoffs'
assert admission['target']['action']=='generation-handoff-create'
manager.sender_admissions.require_no_native(ident)
for key in ('publicationId','startOperationId'):
    manager.sender_admissions.require_no_native(original[key])
receipt=web/'gateway-key-not-dispatched'/ident
raw=(receipt/'receipt.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest()
assert (receipt/'complete').read_text().strip()==digest
parsed=json.loads(raw)
assert parsed['kind']=='HANDOFF' and all(parsed['request'][key]==value for key,value in original.items())
assert not (web/'gateway-key-handoffs'/(ident+'.json')).exists()
print(json.dumps(dict(ids=original, rootAdmissionId=admission['admissionId'],
    rootState=admission['state'], gwtState='NOT_DISPATCHED', gwtReceiptSha256=digest,
    grantRecorded=False, publicationRecorded=False, startupRecorded=False),sort_keys=True))
