"""Read the actual launch selection boundary on R133. No recovery Main start is requested."""
import hashlib
import json
import os
from pathlib import Path
import pwd
import subprocess
import sys

assert sys.flags.optimize == 0 and os.uname().nodename == 'yofc-nm-native-interruption-r133-20261202'
boot, identity, proof_sha = sys.argv[1:]
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip() == boot
root = Path('/var/lib/kura-management-nm-writer')
assert (root.stat().st_dev, root.stat().st_ino) == (2050, 2883592)
home = Path('/opt/eclipse/kura')
launch = Path('/var/lib/kura-recovery-launch')
assert not os.path.lexists(launch/'selection.json')
snapshots = home/'user/snapshots'
def snaps():
    return sorted((p.name, p.stat().st_ino, hashlib.sha256(p.read_bytes()).hexdigest()) for p in snapshots.glob('snapshot_*.xml'))
def core(*args):
    return subprocess.run(['/usr/bin/python3','-I','-B',str(home/'bin/kura_key_service.py'),'--recovery-input',*args],
                          capture_output=True,timeout=60)
def query(name):
    got=core(name, identity)
    assert got.returncode == 0, got.stderr.decode()[:120]
    return json.loads(got.stdout)
def unit(name, prop):
    return subprocess.check_output(['systemctl','show','-P',prop,name],text=True).strip()
assert unit('kura.service','MainPID') == '0'
assert unit('NetworkManager.service','ActiveState') == 'active'
pid=int(unit('kura-management-agent-v2.service','MainPID'))
proc=dict(line.split(':',1) for line in Path(f'/proc/{pid}/status').read_text().splitlines() if ':' in line)
uid=int(proc['Uid'].split()[1])
assert uid == pwd.getpwnam('kura-management-agent').pw_uid > 0 and int(proc['CapEff'],16)==0 and int(proc['NoNewPrivs'])==1
before=snaps()
assert query('inspect-main')['state']=='MAIN_LAUNCH_PREPARED'
state=query('ordinary-snapshot-status')
assert state['state']=='ORDINARY_SNAPSHOT_ABSENT'
# The NM readback is an independent network source, not a recovery Main stop receipt.
rejected=core('publish-ordinary-snapshot',identity,proof_sha)
print('ordinary publisher',rejected.returncode,rejected.stderr.decode().strip(),flush=True)
assert rejected.returncode==1 and not rejected.stdout and b'CONFLICT' in rejected.stderr
assert query('ordinary-snapshot-status')==state and snaps()==before
assert not os.path.lexists(launch/'selection.json') and unit('kura.service','MainPID')=='0'
print(json.dumps({'coreMainPID':0,'agentUid':uid,'agentEffectiveCapabilities':0,'agentNoNewPrivs':1,
                  'networkManager':'active','restoreId':identity,'boot':boot,'ordinarySnapshotState':state['state'],
                  'originalSnapshotSetMatches':True,'selectionExists':False,'snapshotCount':len(before)}))
