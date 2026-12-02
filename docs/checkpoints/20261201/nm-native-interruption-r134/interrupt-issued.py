"""Observe the R134 issued-file publication. Interrupt only this test's own installed CLI."""
import ctypes
import grp
import select
import struct
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

base=Path('/srv/yofc-r134')
root=Path('/var/lib/kura-management-nm-writer')
owner=root/'nm-ownership'
firewall=root/'firewall'
binary='/usr/bin/yofc-management-agent'
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert os.uname().nodename=='yofc-nm-native-interruption-r134-20261202'
assert boot==sys.argv[1] and sys.argv[2]==f'{root.stat().st_dev}:{root.stat().st_ino}'
operation=(base/'operation.id').read_text().strip()
parent=json.loads((base/'prepare.raw').read_bytes())['result']
assert operation==parent['operationId'] and operation not in ('5721ad94-fcaa-44b6-98f9-001e6f173b94','bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233')
assert hashlib.sha256(Path(binary).read_bytes()).hexdigest()=='4e5876829cbc6903dd1bf003cf305ec1f6d8932d80ffcfc64e76966c0d823b66'
group=grp.getgrnam('kura-management').gr_gid
approval=json.dumps({'confirmationToken':parent['confirmationToken']}).encode()
command=[binary,'native-nm-startup',operation]
def call(*args):
    reply=subprocess.run(command+list(args),group=group,input=approval,capture_output=True,timeout=120)
    assert reply.returncode==0,(args[0],reply.returncode,reply.stderr.decode()[:300])
    return json.loads(reply.stdout)
def nft():
    data=json.loads(subprocess.check_output(['/usr/sbin/nft','-j','-a','-p','list','ruleset']))
    def normalize(v):
        if isinstance(v,list): return [normalize(x) for x in v]
        if isinstance(v,dict):
            if 'counter' in v and isinstance(v['counter'],dict):
                return {'counter':{k:(0 if k in ['bytes','packets'] else x) for k,x in v['counter'].items()}}
            return {k:normalize(x) for k,x in v.items()}
        return v
    return normalize(data)
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def identity(path):
    stat=path.stat()
    return [stat.st_dev,stat.st_ino,hashlib.sha256(path.read_bytes()).hexdigest()]
out=base/'evidence/r134-interrupt'
out.mkdir(mode=0o700)
def log(label,data):
    with (out/(label+'.json')).open('x') as f:
        json.dump(data,f,sort_keys=True)
    print(label,json.dumps(data,sort_keys=True),flush=True)
issued=firewall/f'retired-inverse-{boot}-issued.json'
receipt=firewall/f'retired-inverse-{boot}-receipt.json'
authorized=owner/'retired-inverse-approval.json'
protected=[owner/'retirement.json',owner/'transaction.json',owner/f'{operation}.lease.json',
           firewall/'imported-confirmed.json',root/'nm/nat-confirmed.json',firewall/'boot-restore'/f'{boot}.receipt.json']
anchors=[identity(path) for path in protected]
assert not any(p.exists() for p in (authorized,issued,receipt))
assert call('retired-inverse-original')['state']=='NO_APPROVAL'
review=call('retired-inverse-review')
sha=review.pop('reviewSha256')
assert sha==digest(review) and review['operationId']==operation and review['physicalEpoch']['bootId']==boot
initial=nft()
initial_sha=digest(initial)
libc=ctypes.CDLL(None,use_errno=True)
CREATE,DELETE,CLOSE_READ,IS_DIR=0x100,0x200,0x10,0x40000000
def watch(path):
    fd=libc.inotify_init1(os.O_CLOEXEC|os.O_NONBLOCK)
    assert fd>=0
    assert libc.inotify_add_watch(fd,os.fsencode(path),CREATE|DELETE|CLOSE_READ)>=0
    return fd
def events(fd,timeout):
    if not select.select([fd],[],[],timeout)[0]: return []
    data=os.read(fd,65536)
    rows=[]
    i=0
    while i<len(data):
        wd,mask,cookie,length=struct.unpack_from('iIII',data,i)
        assert wd>=0,'inotify queue overflow'
        start=i+16
        rows.append((mask,data[start:start+length].rstrip(b'\0')))
        i=start+length
    return rows
# Calibrate real directory-close notification on an independent test directory.
cal=out/'calibration'
cal.mkdir()
fd=watch(cal)
with (cal/'temporary').open('xb') as f:
    f.write(b'calibration');f.flush();os.fsync(f.fileno())
    os.link(cal/'temporary',cal/'published')
    (cal/'temporary').unlink()
    d=os.open(cal,os.O_RDONLY|os.O_DIRECTORY)
    os.fsync(d)
    os.close(d)
sample=events(fd,2)
os.close(fd)
assert any(mask & IS_DIR and mask & CLOSE_READ and not name for mask,name in sample)
prepared=call('retired-inverse-prepare',sha)
assert prepared['state']=='RETIRED_INVERSE_PREPARED' and digest(nft())==initial_sha
log('prepared',{'review':review,'reviewSha256':sha,'nftSha256':initial_sha,
                'directorySyncCloseObservedInCalibration':True,'protectedOriginals':len(anchors)})
fd=watch(firewall)
cpus=sorted(os.sched_getaffinity(0))
assert len(cpus)>=2
os.sched_setaffinity(0,{cpus[0]})
os.setpriority(os.PRIO_PROCESS,0,-5)
def normal_child():
    os.sched_setaffinity(0,set(cpus[1:]))
    os.setpriority(os.PRIO_PROCESS,0,0)
with (out/'child.stdout').open('xb') as stdout,(out/'child.stderr').open('xb') as stderr:
    proc=subprocess.Popen(command+['retired-inverse-apply',sha],group=group,stdin=subprocess.PIPE,
                          stdout=stdout,stderr=stderr,preexec_fn=normal_child)
    handle=os.pidfd_open(proc.pid)
    try:
        assert Path(f'/proc/{proc.pid}/exe').resolve()==Path(binary)
        proc.stdin.write(approval)
        proc.stdin.close()
        until=time.monotonic()+120
        linked=unlinked=stopped=False
        while time.monotonic()<until and not stopped:
            assert proc.poll() is None,'child finished before the specified boundary'
            for mask,name in events(fd,0.1):
                if mask & CREATE and name==os.fsencode(issued.name):
                    linked=True
                elif linked and mask & DELETE and name.startswith(b'.yofc-') and name.endswith(b'.new'):
                    unlinked=True
                elif unlinked and mask & CLOSE_READ and mask & IS_DIR and not name:
                    signal.pidfd_send_signal(handle,signal.SIGSTOP)
                    stopped=True
                    break
        assert stopped, 'did not observe the issued-file directory close'
        _,status=os.waitpid(proc.pid,os.WUNTRACED)
        assert os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP
        current=nft()
        issued_identity=identity(issued)
        intent=json.loads(issued.read_bytes())
        observation={'operationId':operation,'physicalEpoch':review['physicalEpoch'],'pid':proc.pid,
             'issuedIdentity':issued_identity,'completeReceiptPresent':receipt.exists(),
             'initialNftSha256':initial_sha,'stoppedNftSha256':digest(current),
             'directoryClosedAfterTemporaryUnlink':True,'originalGeneration':review['expectedGeneration']}
        log('issued-child-stopped',observation)
        assert issued.stat().st_nlink==1 and not receipt.exists() and current==initial
        assert intent['physicalEpoch']==review['physicalEpoch'] and intent['expectedGeneration']==review['expectedGeneration']
        for key in ('wireSha256','batchSha256','operationId'): assert intent[key]==review[key]
        signal.pidfd_send_signal(handle,signal.SIGKILL)
        assert proc.wait(10)==-signal.SIGKILL
    finally:
        if proc.poll() is None:
            signal.pidfd_send_signal(handle,signal.SIGCONT)
            proc.wait(120)
        os.close(handle)
        os.close(fd)
        os.sched_setaffinity(0,set(cpus))
        os.setpriority(os.PRIO_PROCESS,0,0)
def check_unknown():
    report=call('retired-inverse-original')
    assert report['state']=='OUTCOME_UNKNOWN' and report['physicalEpoch']==review['physicalEpoch']
    assert report['operationId']==operation and report['reviewSha256']==sha
    assert not receipt.exists() and identity(issued)==issued_identity
    assert digest(nft())==initial_sha and [identity(p) for p in protected]==anchors
    return report
unknown=check_unknown()
assert call('retired-inverse-review')=={**review,'reviewSha256':sha}
log('same-epoch-original',{'original':unknown,'generation':review['expectedGeneration'],
        'exactSourceReviewRepeated':True,'kernelSha256':initial_sha,'childExit':-signal.SIGKILL})
retry=subprocess.run(command+['retired-inverse-apply',sha],group=group,input=approval,
                     capture_output=True,timeout=120)
assert retry.returncode==1 and b'OUTCOME_UNKNOWN' in retry.stderr and not retry.stdout
reason=retry.stderr.decode().strip()
assert 'immediately succeeding generation' in reason,reason
assert check_unknown()==unknown
assert call('retired-inverse-review')=={**review,'reviewSha256':sha}
log('unresolved',{'original':unknown,'cliExit':retry.returncode,'reason':reason,
    'issuedIdentity':issued_identity,'nftSha256':initial_sha,'generation':review['expectedGeneration'],
    'originalsIdentical':len(anchors),'completedReceiptPresent':False})
# Check the installed non-root Agent's actual socket and the old ownership fence.
import socket,uuid
def unit_pid(unit):
    return int(subprocess.check_output(['/usr/bin/systemctl','show','-P','MainPID',unit],text=True))
agent=unit_pid('kura-management-agent-v2.service')
nm=unit_pid('NetworkManager.service')
assert agent>1 and nm>1 and unit_pid('kura.service')==0
status=dict(l.split(':',1) for l in Path(f'/proc/{agent}/status').read_text().splitlines() if ':' in l)
assert set(status['Uid'].split())=={'995'} and int(status['CapEff'],16)==0 and int(status['NoNewPrivs'])==1
with socket.socket(socket.AF_UNIX) as sock:
    sock.settimeout(45)
    sock.connect('/run/kura-management-agent-runtime/control.sock')
    pid,uid,_=struct.unpack('3i',sock.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
    assert (pid,uid)==(agent,995)
    msg={'version':1,'kind':'request','requestId':str(uuid.uuid4()),'method':'network.nm.writer.review',
         'params':{'handoverOperationId':operation}}
    body=json.dumps(msg).encode()
    sock.sendall(struct.pack('>I',len(body))+body)
    with sock.makefile('rb') as f:
        n,=struct.unpack('>I',f.read(4))
        assert 0<n<=1024*1024
        response=json.loads(f.read(n))
    assert response['requestId']==msg['requestId'] and response.get('error')=='FORBIDDEN',response.get('error')
points=subprocess.check_output(['busctl','--system','get-property','org.freedesktop.NetworkManager',
    '/org/freedesktop/NetworkManager','org.freedesktop.NetworkManager','Checkpoints'],text=True).strip()
assert points=='ao 0' and check_unknown()==unknown
log('fenced',{'originalOperation':operation,'writerReview':response['error'],'checkpoints':0,
              'coreMainPid':0,'agentUid':uid,'agentMainPid':pid,'netManagerPid':nm,
              'effectiveCapabilities':0,'noNewPrivileges':True})
