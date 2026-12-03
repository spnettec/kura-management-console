"""Continue only the original issued store operation from its installed CLI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

root=Path('/srv/yofc-r260')
record=json.loads((root/'store-unsettled.json').read_text())
operation=record['operationId']
site=Path('/').stat()
assert record['root']==f'{site.st_dev}:{site.st_ino}'
assert sha256(Path('/etc/machine-id').read_bytes()).hexdigest()==(root/'machine.sha256').read_text().split()[0]
history=Path('/var/lib/kura-provider-rewrap')/operation
pending=Path('/var/lib/kura-key-service/provider-rewrap-pending.json')
namespace=json.loads((root/'publish-admission.json').read_text())['namespaceSha256']
target=Path('/opt/eclipse/kura/data/store.save')
command=['python3','-I','-B','/opt/eclipse/kura/bin/kura_key_service.py','--provider-store-rewrap']
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
def original():
    assert target.stat().st_ino==record['currentInode']
    assert digest(target)==record['workingSha256']
    assert digest(history/'intent.json')==record['intentSha256']
    assert digest(history/'original.save')==record['archivedSha256']
assert digest(pending)==record['pendingSha256']
assert not (history/'completed.json').exists()
original()
observed=json.loads(subprocess.check_output([*command,'read',operation,namespace],text=True))
assert observed['state']=='UNKNOWN' and observed['operationId']==operation
success=json.loads(subprocess.check_output([*command,'continue',operation,namespace],text=True))
assert success['state']=='SUCCEEDED' and success['operationId']==operation
assert success['originalSha256']==record['archivedSha256'] and success['currentSha256']==record['workingSha256']
original()
assert not pending.exists()
assert success==json.loads(subprocess.check_output([*command,'read',operation,namespace],text=True))
assert sum(1 for p in history.iterdir() if p.name=='completed.json')==1
result={**success,'currentInode':target.stat().st_ino,'completedSha256':digest(history/'completed.json')}
with (root/'store-completed-proof.json').open('x') as stream:
    print(json.dumps(result,sort_keys=True),file=stream)
print(json.dumps(result,sort_keys=True))
