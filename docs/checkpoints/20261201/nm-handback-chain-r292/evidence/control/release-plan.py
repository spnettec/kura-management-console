"""Prepare and read a release plan on the retired R236 original."""
import grp
import hashlib
import json
from pathlib import Path
import subprocess
import uuid

base = Path('/srv/yofc-r292')
writer = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == base / 'release'
assert (base / 'root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert (base / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
parent = (base / 'operation.id').read_text().strip()
matrix = (base / 'matrix-operation.id').read_text().strip()
restore = (base / 'restore.id').read_text().strip()
token = json.loads((base / 'prepare.raw').read_bytes())['result']['confirmationToken']
wire = json.dumps({'confirmationToken':token}).encode()
actor = ['/usr/bin/yofc-management-agent','native-nm-startup',parent]
record = writer/'nm-ownership'/f'{parent}.handback-release-plan.json'


def command(phase, label, nm=matrix, rec=restore, *extra, expect=0):
    child = subprocess.run([*actor,phase,nm,rec,*extra], input=wire, capture_output=True,
                           group=grp.getgrnam('kura-management').gr_gid,timeout=65)
    print(label,'exit',child.returncode,flush=True)
    if child.stderr:
        print(child.stderr.decode().strip(),flush=True)
    assert child.returncode == expect
    if expect:
        return child.stderr.decode()
    with Path(f'{label}.raw').open('xb') as output:
        output.write(child.stdout)
    return json.loads(child.stdout)


def state():
    output=subprocess.check_output(['systemctl','show','-P','MainPID','kura.service'],text=True).strip()
    assert output=='0'
    assert not Path('/var/lib/kura-recovery-launch/selection.json').exists()
    return subprocess.check_output(['nft','-j','-s','-a','list','ruleset'])


before=state()
assert not record.exists()
response=command('handback-release-review','release-review')
review=response['review']
expected=response['reviewSha256']
assert review['state']=='NM_HANDBACK_RELEASE_REVIEWED' and review['ownerGrant'] is False and review['kernelEffect'] is False
published=json.loads((base/'r230/publication-publish.raw').read_bytes())
assert review['operationId']==parent and review['restoreId']==restore and review['matrixOperationId']==matrix
assert review['snapshotId']==published['snapshotId'] and review['snapshotSha256']==published['publishedSha256']
actual=Path('/').stat()
assert review['systemRoot']=={'device':str(actual.st_dev),'inode':str(actual.st_ino)}
startup=review['startupFiles']
assert len(startup['retainedAgentFiles'])==5 and startup['unit']=='kura.service'
paths={item['path']:item for item in startup['retainedAgentFiles']}
assert paths.keys()=={'/etc/kura-startup/nm-owner.jvm.args','/etc/kura/network-owner-agent','/etc/kura/firewall-owner-agent',
                      '/opt/eclipse/kura/framework/network-owner-agent','/opt/eclipse/kura/framework/firewall-owner-agent'}
ordinary=startup['ordinaryArguments']
assert ordinary['path']=='/etc/kura-startup/nm-owner.jvm.args'
for path,item in paths.items():
    assert Path(path).exists() and not Path(item['retainAs']).exists()
    print(Path(path).name,item['image']['inode'],item['image']['sha256'],item['retainAs'])
print('Original ordinary argument image',ordinary['image']['inode'],ordinary['image']['sha256'])
print('Review digest',expected,'publication receipt',review['publicationReceiptSha256'],flush=True)
assert 'CONFLICT' in command('handback-release-prepare','wrong-review',matrix,restore,'0'*64,expect=1)
assert not record.exists()
prepared=command('handback-release-prepare','release-prepare',matrix,restore,expected)
assert prepared=={'schemaVersion':1,'state':'NM_HANDBACK_RELEASE_PREPARED','reviewSha256':expected,'review':review}
original=command('handback-release-original','release-original')
assert original==prepared
observed=record.stat()
assert record.is_file() and observed.st_uid==0 and observed.st_mode&0o777==0o600
for path,item in paths.items():
    first=Path(path).stat()
    assert first.st_ino==item['image']['inode'] and first.st_dev==item['image']['device']
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==item['image']['sha256']
    assert not Path(item['retainAs']).exists()
assert state()==before
print('Prepared original release',review['operationId'],review['matrixOperationId'],review['restoreId'],
      observed.st_ino,hashlib.sha256(record.read_bytes()).hexdigest(), 'ownerGrant=false; kernel and fences unchanged')
