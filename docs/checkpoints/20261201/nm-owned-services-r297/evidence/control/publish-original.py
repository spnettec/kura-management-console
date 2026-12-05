"""Continue the stopped R229 original through retirement, inverse, and Core publication."""
import grp
import hashlib
import json
from pathlib import Path
import subprocess

base = Path('/srv/yofc-r297')
writer = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == base / 'r230'
assert (base / 'root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert (base / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
parent = (base / 'operation.id').read_text().strip()
matrix = (base / 'matrix-operation.id').read_text().strip()
restore = (base / 'restore.id').read_text().strip()
assert json.loads(Path('stopped-nat-original.raw').read_bytes())['state'] == 'OBSERVED'
wire = json.dumps({'confirmationToken':json.loads((base / 'prepare.raw').read_bytes())['result']['confirmationToken']}).encode()
actor = ['/usr/bin/yofc-management-agent','native-nm-startup',parent]
helper = ['/usr/bin/python3','-I','-B','/opt/eclipse/kura/bin/kura_key_service.py','--recovery-input','nm-handback']


def invoke(label, command, options):
    process=subprocess.run(command,input=wire,capture_output=True,timeout=125,**options)
    print(label,'exit',process.returncode,flush=True)
    with Path(f'{label}.raw').open('xb') as file:
        file.write(process.stdout)
    if process.returncode:
        print(process.stderr.decode(errors='replace').strip(),flush=True)
        raise SystemExit(process.returncode)
    value=json.loads(process.stdout)
    print({k:value[k] for k in ('state','operationId','matrixOperationId','restorationSha256','retirementSha256','sourceProofSha256',
         'reviewSha256','approvalSha256','readback','changes','ownerGrant','snapshotId','publishedSha256','file') if k in value},flush=True)
    return value


def native(phase, expected, *args):
    result=invoke(phase,[*actor,phase,*args],{'group':grp.getgrnam('kura-management').gr_gid})
    assert result['state']==expected and result.get('operationId',parent)==parent
    return result


def core(phase, label, *args):
    return invoke(label,[*helper,phase,restore,parent,matrix,*args],{})


def signature(path):
    st=path.stat()
    return st.st_dev,st.st_ino,hashlib.sha256(path.read_bytes()).hexdigest()


def main(unit):
    return subprocess.check_output(['systemctl','show','-P','MainPID',unit],text=True).strip()


# kura-dhcp.service is not running after a real boot in agent-owned mode (the
# managed DHCP daemon has no boot owner; see the R290 README). Keep it out of the
# continuity precondition and record its state separately.
units=['NetworkManager.service','kura-management-agent-v2.service','named.service']
print('kura-dhcp.service at publication', main('kura-dhcp.service'), flush=True)
pids={name:main(name) for name in units}
assert all(int(value)>1 for value in pids.values()) and main('kura.service')=='0'
snapshots=Path('/opt/eclipse/kura/user/snapshots')
originals={p:signature(p) for p in snapshots.glob('snapshot_*.xml')}
assert len(originals)==3
candidate=base/'handback-candidate.xml'
candidate_sha=signature(candidate)[2]
retirement=native('retire','RETIRED')
assert native('retirement-original','RETIRED')==retirement
review=native('retired-inverse-review','RETIRED_INVERSE_REVIEWED')
digest=review['reviewSha256']
native('retired-inverse-prepare','RETIRED_INVERSE_PREPARED',digest)
inverse=native('retired-inverse-apply','RETIRED_INVERSE_APPLIED',digest)
assert native('retired-inverse-original','RETIRED_INVERSE_APPLIED')==inverse
source=native('retired-handback-source','RETIRED_HANDBACK_SOURCE_VERIFIED',matrix)
assert source['matrixOperationId']==matrix and source['ownerGrant'] is False
assert core('status','publication-status-before')=={'state':'NM_HANDBACK_ABSENT'}
review=core('review','publication-review')
assert review['changes']==['net.interface.y289edit.config.ip4.address'] and review['candidateSha256']==candidate_sha
assert review['network']['ownerGrant'] is False and core('review','publication-review-repeat')==review
receipt=core('publish','publication-publish',review['reviewSha256'])
assert receipt['state']=='NM_HANDBACK_PUBLISHED' and receipt['publishedSha256']==candidate_sha
assert core('status','publication-status-after')==receipt
published=snapshots/f"snapshot_{receipt['snapshotId']}.xml"
assert signature(published)==(int(receipt['file']['device']),int(receipt['file']['inode']),candidate_sha)
assert {p:signature(p) for p in snapshots.glob('snapshot_*.xml') if p!=published}==originals
assert not Path('/var/lib/kura-recovery-launch/selection.json').exists()
assert {name:main(name) for name in units}==pids and main('kura.service')=='0'
print('Published',published.name,candidate_sha,'with original snapshots and live providers',pids,flush=True)
