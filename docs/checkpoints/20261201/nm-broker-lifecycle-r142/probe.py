import errno
import grp
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import struct
import subprocess
import sys
import uuid
ROOT = Path('/srv/r142')
assert socket.gethostname() == 'yofc-nm-broker-r142-20261203'
assert (Path('/').stat().st_dev,Path('/').stat().st_ino) == (191,11723402)
units = ['kura-management-nm-observer','kura-management-nm-writer']
def call(method, params=None):
    request=dict(version=1,kind='request',requestId=str(uuid.uuid4()),method=method,params=params)
    data=json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(12)
        client.connect('/run/kura-management-agent-runtime/control.sock')
        client.sendall(struct.pack('>I',len(data))+data)
        with client.makefile('rb') as stream:
            size, = struct.unpack('>I',stream.read(4))
            assert 0<size<=1048576
            reply=json.loads(stream.read(size))
    assert reply['requestId']==request['requestId']
    return {k:reply[k] for k in ('error','result') if k in reply}
def system(*args):
    return subprocess.check_output(['systemctl',*args],text=True).strip()
def info(path):
    st=path.lstat()
    return [st.st_dev,st.st_ino,stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,hashlib.sha256(path.read_bytes()).hexdigest()]
phase=sys.argv[1]
enabled=phase in ('enabled','re-enabled')
absent=phase in ('removed','purged','cold-unpacked')
if phase=='unprivileged':
    assert os.geteuid()!=0
    for unit in units:
        with socket.socket(socket.AF_UNIX) as s:
            try:s.connect('/run/'+unit+'.sock')
            except PermissionError as e:assert e.errno==errno.EACCES
            else:raise RuntimeError('ordinary user unexpectedly admitted')
    print('ordinary user EACCES at both sockets')
    sys.exit(0)
agentpid=int(system('show','-P','MainPID','kura-management-agent-v2'))
nmpid=int(system('show','-P','MainPID','NetworkManager'))
assert min(agentpid,nmpid)>1
status=dict(line.split(':',1) for line in Path(f'/proc/{agentpid}/status').read_text().splitlines() if ':' in line)
assert all(int(uid)>0 for uid in status['Uid'].split()) and status['NoNewPrivs'].strip()=='1'
assert all(int(status[k],16)==0 for k in ('CapEff','CapBnd','CapAmb'))
assert call('agent.status')['result']['agentAvailable'] and not call('remote.status')['result']['enabled']
files=['/etc/kura-management-nm-observer/config.json','/etc/kura-management-agent-runtime/agent.env','/var/lib/kura-management-agent-admin/initialization.json','/var/lib/kura-management-agent-runtime/results.sqlite.plan-key','/var/lib/kura-management-agent-runtime/remote-management.json']
fingerprints={p:info(Path(p)) for p in files}
baseline=ROOT/'file-identities.json'
if phase=='disabled':
    with baseline.open('x') as f:json.dump(fingerprints,f)
else:assert json.loads(baseline.read_bytes())==fingerprints, 'retained file identity changed'
generation=system('show','-P','InvocationID','init.scope')
pids=[agentpid,nmpid,system('show','-P','InvocationID','kura-management-agent-v2'),system('show','-P','InvocationID','NetworkManager')]
pidpath=ROOT/'before-pids.json'
if phase=='disabled':
    pidpath.write_text(json.dumps(pids))
elif phase=='cold-unpacked':
    assert all(pids[i]!=json.loads(pidpath.read_bytes())[i] for i in (2,3))
    (ROOT/'cold-pids.json').write_text(json.dumps(pids))
else:
    expected=ROOT/'cold-pids.json' if (ROOT/'cold-pids.json').exists() else pidpath
    assert pids==json.loads(expected.read_bytes())
for unit in units:
    path=Path('/run',unit+'.sock')
    if enabled:
        st=path.stat()
        assert stat.S_ISSOCK(st.st_mode) and stat.S_IMODE(st.st_mode)==0o660 and st.st_uid==0 and st.st_gid==grp.getgrnam('kura-management-agent').gr_gid
        assert system('show','-P','ActiveState',unit+'.socket')=='active'
    else:assert not path.exists(),path
for unit in [u+'.socket' for u in units]+['kura-management-nm-firewall-boot.service']:
    if phase in ('removed','purged'):
        assert system('show','-P','LoadState',unit)=='not-found'
    else:
        assert system('show','-P','LoadState',unit)=='loaded'
        assert system('show','-P','UnitFileState',unit)==('enabled' if enabled else 'disabled')
if enabled:
    for unit,bounds in zip(units,['','cap_net_admin']):
        actor=unit+'@r142.service'
        assert system('show','-P','NoNewPrivileges',actor)=='yes'
        assert system('show','-P','CapabilityBoundingSet',actor)==bounds
        assert system('show','-P','ProtectSystem',actor)=='strict'
    assert system('show','-P','ConditionResult','kura-management-nm-firewall-boot.service')=='no'
    assert system('show','-P','ActiveState','kura-management-nm-firewall-boot.service')=='inactive'
writer=call('network.nm.writer.review',{'handoverOperationId':str(uuid.uuid4())})
print(json.dumps(dict(phase=phase,remoteEnabled=False,agentUid=int(status['Uid'].split()[0]),agentPid=agentpid,nmPid=nmpid,serviceIds=pids[2:],writerReview=writer,filesCompared=len(files)),sort_keys=True),flush=True)
