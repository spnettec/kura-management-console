"""Verify the original unresolved R258 installation without starting it."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

evidence=Path(sys.argv[1])
scene=(evidence/'id').read_text().strip()
docker=['docker','--context','orbstack']
state=subprocess.check_output([*docker,'inspect','-f','{{.Id}} {{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}}',scene],
                              text=True).strip()
assert state==f'{scene} exited 0 false'
print(state)

def original(path):
    payload=subprocess.check_output([*docker,'cp',f'{scene}:{path}','-'])
    with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
        member,=archive.getmembers()
        return member,archive.extractfile(member).read() if member.isfile() else None

def check_catalog(name):
    rows=original('/srv/yofc-r258/'+name)[1].decode().splitlines()
    for row in rows:
        sha,path=row.split(maxsplit=1)
        assert hashlib.sha256(original(path)[1]).hexdigest()==sha
    return len(rows)

assert check_catalog('pending.sha256')==1
assert check_catalog('unresolved.sha256')==2
count=check_catalog('original-durable.sha256')
assert count==70
pending=json.loads(original('/var/lib/kura-management-agent-admin/.source-update-pending.json')[1])
assert pending['retainedEnrollment']['bindingGeneration']==2
assert pending['requestId']=='d99e1a55-2215-4e39-bf53-64f857bc2418'
mask=original('/etc/systemd/system/kura-management-agent-v2.service')[0]
assert mask.issym() and mask.linkname=='/dev/null' and mask.uid==mask.gid==0
dpk=original('/var/lib/dpkg/status')[1].decode().split('\n\n')
for package,status in (('kura-core','installed'),('kura-management-agent','half-configured')):
    row,=[item for item in dpk if item.startswith(f'Package: {package}\n')]
    assert next(line for line in row.splitlines() if line.startswith('Status: ')).split()[-1]==status
    print(package,status)
print('Original UNKNOWN, pending mask, two durable maintenance receipts and',count,'retained files')
