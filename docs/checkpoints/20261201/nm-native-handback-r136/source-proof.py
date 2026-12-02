import grp
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys

base = Path('/srv/yofc-r133')
root = Path('/var/lib/kura-management-nm-writer')
boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert sys.flags.optimize == 0 and socket.gethostname() == 'yofc-nm-native-interruption-r133-20261202'
assert boot == sys.argv[1] and (root.stat().st_dev,root.stat().st_ino) == (2050,2883592)
op = (base/'operation.id').read_text().strip()
matrix = (base/'matrix-operation.id').read_text().strip()
token = json.loads((base/'prepare.raw').read_bytes())['result']['confirmationToken']
group = grp.getgrnam('kura-management').gr_gid
assert op == 'bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233' and matrix == 'cd2c5ad6-1295-48c8-81b6-9e6d982e567c'


def read(txn, key):
    return subprocess.run(['/usr/bin/yofc-management-agent','native-nm-startup',op,'retired-handback-source',txn],
                          group=group,input=json.dumps({'confirmationToken':key}).encode(),capture_output=True,timeout=90)


for txn, key, label in [(matrix,'0'*32,'wrong token'),(op,token,'wrong network transaction')]:
    result = read(txn,key)
    assert result.returncode == 1 and not result.stdout
    print(label,'exit',result.returncode,flush=True)
result = read(matrix,token)
if result.returncode:
    print(result.stderr.decode().strip()[:420],flush=True)
    raise SystemExit(result.returncode)
proof = json.loads(result.stdout)
assert proof['state'] == 'RETIRED_HANDBACK_SOURCE_VERIFIED' and proof['ownerGrant'] is False
assert proof['writerRoot'] == {'device':2050,'inode':2883592} and proof['physicalEpoch']['bootId']==boot
assert proof['operationId']==op and proof['matrixOperationId']==matrix
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
assert proof['matrixReceiptSha256']==digest(root/'nm/history'/f'{matrix}.receipt.json')
assert proof['profileIntentSha256']==digest(root/'nm/history'/f'{matrix}.profile.intent.json')
assert proof['retirementSha256']==digest(root/'nm-ownership/retirement.json')
assert proof['currentInverseSha256']==digest(root/'firewall'/f'retired-inverse-{boot}-receipt.json')
repeat=read(matrix,token)
assert repeat.returncode==0 and json.loads(repeat.stdout)==proof
print(json.dumps(proof,sort_keys=True),flush=True)
