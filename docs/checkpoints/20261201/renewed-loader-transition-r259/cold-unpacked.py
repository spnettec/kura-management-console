"""Read the stopped R259 Core unpack fence and original Agent intent."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tarfile

evidence = Path(sys.argv[1])
scene = (evidence/'id').read_text().strip()
docker = ['docker','--context','orbstack']
fmt = '{{.Id}} {{.State.Status}} {{.State.Pid}} {{.State.OOMKilled}} {{json .Mounts}}'
state = subprocess.check_output([*docker,'inspect','-f',fmt,scene],text=True).strip()
assert state == f'{scene} exited 0 false []'

def read(path):
    raw = subprocess.check_output([*docker,'cp',f'{scene}:{path}','-'])
    with tarfile.open(fileobj=BytesIO(raw)) as archive:
        item, = archive.getmembers()
        return item, archive.extractfile(item).read() if item.isfile() else None

for name, count in (('pending.sha256',1),('cold-fence.sha256',2)):
    listing = read('/srv/yofc-r259/'+name)[1].decode().splitlines()
    assert len(listing)==count
    for line in listing:
        digest,path=line.split(maxsplit=1)
        assert sha256(read(path)[1]).hexdigest()==digest
        print(digest,path)
mask,_=read('/etc/systemd/system/kura-management-agent-v2.service')
assert mask.issym() and mask.linkname=='/dev/null' and mask.uid==mask.gid==0
database=read('/var/lib/dpkg/status')[1].decode().split('\n\n')
for package,state in (('kura-core','unpacked'),('kura-management-agent','installed')):
    entry,=[row for row in database if row.startswith('Package: '+package+'\n')]
    assert next(line for line in entry.splitlines() if line.startswith('Status: ')).split()[-1]==state
    print(package,state,next(line for line in entry.splitlines() if line.startswith('Version: ')))
print('Stopped original Root retains Core fence, approved intent and Agent mask.')
