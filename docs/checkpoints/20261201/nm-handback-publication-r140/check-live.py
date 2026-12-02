"""Run installed entry points with new identifiers on the R140 package fixture."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import uuid

home = Path('/opt/eclipse/kura')
base = Path('/srv/yofc-r140')
bin_dir = (home / 'bin').resolve(strict=True)
assert socket.gethostname() == 'yofc-nm-publish-r140-20261203'
assert subprocess.check_output(['systemctl', 'show', '-P', 'MainPID', 'kura.service'], text=True).strip() == '0'
sys.path.insert(0, str(bin_dir))
import kura_key_service as protocol

def invoke(*args, data=None, allow_error=False):
    r = subprocess.run(['/usr/bin/python3','-I','-B', str(bin_dir / 'kura_key_service.py'), '--recovery-input', *args],
                       input=data, capture_output=True, timeout=120)
    print('Core', args[0:2], 'exit', r.returncode, flush=True)
    if r.returncode:
        print(r.stderr.decode().strip()[-350:], flush=True)
        if allow_error:
            return r.returncode
        raise SystemExit(r.returncode)
    return json.loads(r.stdout)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

ids = base / 'original-ids.json'
if not ids.exists():
    with ids.open('x') as stream:
        json.dump(['rec-'+str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())], stream)
restore, parent, matrix = json.loads(ids.read_bytes())
print('Root',os.stat('/').st_dev, os.stat('/').st_ino, 'restore',restore,'handover',parent,'matrix',matrix,flush=True)
journal=Path('/var/lib/kura-key-service/nm-handbacks')/parent
assert not journal.exists()
snapdir=home/'user/snapshots'
def catalog():
    return [(p.name,p.stat().st_ino,digest(p)) for p in sorted(snapdir.glob('snapshot_*.xml'))]
original=catalog()
assert original
status=lambda:invoke('nm-handback','status',restore,parent,matrix)
assert status()=={'state':'NM_HANDBACK_ABSENT'}
with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
    client.settimeout(30)
    client.connect(protocol.SOCKET)
    assert protocol.peer(client)[1]==0
    protocol.send_frame(client,{'schema':1,'action':'core-validation-info'})
    client.shutdown(socket.SHUT_WR)
    info=protocol.decode(protocol.read_frame(client))
    assert client.recv(1)==b'' and info.get('state')=='CORE_CREDENTIALS_READY',info.get('error')
current=invoke('original',restore)
if current['state']=='RECOVERY_INPUT_ABSENT':
    p=max(snapdir.glob('snapshot_*.xml'),key=lambda f:int(f.name[9:-4]))
    raw=p.read_bytes()
    # Use the package fixture's own ordinary snapshot and store the input privately.
    source=base/(hashlib.sha256(raw).hexdigest()+'.xml')
    if not source.exists():
        with source.open('xb') as out: out.write(raw)
        source.chmod(0o600)
    mode='plain' if raw.lstrip().startswith(b'<') else 'aes-gcm'
    from xml.etree import ElementTree
    policy = ('logical-v1' if mode == 'plain' and
              ElementTree.fromstring(raw).get('passwordEncoding') == 'BASE64_LOGICAL_V1' else 'authenticated')
    print('Snapshot mode',mode,'declared password policy',policy,flush=True)
    current=invoke('stage',restore,str(source),digest(source),mode,policy,info['bindingSha256'])
assert current==invoke('original',restore) and current['state']=='RECOVERY_INPUT_STAGED'
print('Staged digest',current['snapshotSha256'],flush=True)
prepared=invoke('prepare-main',restore)
assert prepared['state']=='MAIN_LAUNCH_PREPARED'
assert invoke('inspect-main',restore)['state']=='MAIN_LAUNCH_PREPARED'
rc=invoke('nm-handback','review',restore,parent,matrix,data=b'{}',allow_error=True)
assert rc==1 and not journal.exists() and catalog()==original
assert status()=={'state':'NM_HANDBACK_ABSENT'}
assert not Path('/var/lib/kura-recovery-launch/selection.json').exists()
print('Ordinary snapshot inode and digest retained; no handback record or Main selection',flush=True)
