"""Verify stopped R260 archives and the exact selected store.save inode."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

evidence=Path(sys.argv[1])
phase=sys.argv[2]
scene=(evidence/'id').read_text().strip()
docker=['docker','--context','orbstack']
fmt='{{.Id}} {{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}} {{json .Mounts}}'
assert subprocess.check_output([*docker,'inspect','-f',fmt,scene],text=True).strip()==f'{scene} exited 0 false []'

def archive(path):
    raw=subprocess.check_output([*docker,'cp',f'{scene}:{path}','-'])
    with tarfile.open(fileobj=BytesIO(raw)) as tar:
        item,=tar.getmembers()
        assert item.isfile(),path
        return tar.extractfile(item).read()

def match(path,expected):
    actual=sha256(archive(path)).hexdigest()
    assert actual==expected,path
    print(actual,path)

row=json.loads(archive('/srv/yofc-r260/store-unsettled.json'))
assert row['status']=='UNKNOWN'
op=row['operationId']
history='/var/lib/kura-provider-rewrap/'+op
match(history+'/original.save',row['archivedSha256'])
match(history+'/intent.json',row['intentSha256'])
match('/opt/eclipse/kura/data/store.save',row['workingSha256'])
if phase=='before':
    match('/var/lib/kura-key-service/provider-rewrap-pending.json',row['pendingSha256'])
else:
    final=json.loads(archive('/srv/yofc-r260/store-completed-proof.json'))
    assert final['operationId']==op and final['state']=='SUCCEEDED'
    match(history+'/completed.json',final['completedSha256'])
pair=json.loads(archive('/srv/yofc-r260/before-providers.json'))
match('/opt/eclipse/kura/data/provider-r260-a.p12',pair['pkcs12']['sha256'])
machine=archive('/srv/yofc-r260/machine.sha256').decode().split()[0]
match('/etc/machine-id',machine)
print(scene,phase,'phase immutable bytes matched')
