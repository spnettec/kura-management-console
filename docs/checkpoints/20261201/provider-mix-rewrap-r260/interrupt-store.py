"""Observe the real store.save atomic exchange and stop only its approved CLI."""
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import select
import signal
import struct
import subprocess
import uuid

root=Path('/srv/yofc-r260')
site=Path('/')
assert os.geteuid()==0 and f'{site.stat().st_dev}:{site.stat().st_ino}'==(root/'root').read_text().strip()
assert sha256(Path('/etc/machine-id').read_bytes()).hexdigest()==(root/'machine.sha256').read_text().split()[0]
target=Path('/opt/eclipse/kura/data/store.save').resolve(strict=True)
data=target.parent
before=target.stat()
operation=str(uuid.uuid4())
opened=root/'store-operation.json'
with opened.open('x') as stream:
    json.dump(dict(operationId=operation,originalSha256=sha256(target.read_bytes()).hexdigest(),
                   originalInode=before.st_ino,root=(root/'root').read_text().strip()),stream)
namespace=json.loads((root/'publish-admission.json').read_text())['namespaceSha256']
directory=Path('/var/lib/kura-provider-rewrap')/operation
pending=Path('/var/lib/kura-key-service/provider-rewrap-pending.json')
assert not directory.exists() and not pending.exists()
command=['/usr/bin/python3','-I','-B','/opt/eclipse/kura/bin/kura_key_service.py','--provider-store-rewrap']
child_command=[*command,'apply',operation,namespace]
libc=ctypes.CDLL(None,use_errno=True)
fd=libc.inotify_init1(os.O_CLOEXEC|os.O_NONBLOCK)
assert fd>=0
try:
    assert libc.inotify_add_watch(fd,os.fsencode(data),0x80)>=0
    poll=select.poll()
    poll.register(fd,select.POLLIN)
    with (root/'store-apply-product.log').open('xb') as output:
        tracer=subprocess.Popen(['/usr/bin/strace','-qq','-e','trace=renameat,renameat2,fsync',
            '-e','inject=fsync:delay_enter=900ms','-o',str(root/'store-apply-syscalls.log'),*child_command],
            stdout=output,stderr=subprocess.STDOUT)
        exchanged=False
        for _ in range(140):
            if tracer.poll() is not None:
                break
            if not poll.poll(500):
                continue
            events=os.read(fd,65536)
            offset=0
            while offset<len(events):
                _,mask,_,length=struct.unpack_from('iIII',events,offset)
                name=events[offset+16:offset+16+length].split(b'\0',1)[0]
                offset+=16+length
                if name==b'store.save' and mask&0x80:
                    exchanged=True
                    break
            if exchanged:
                break
        if not exchanged:
            result=tracer.wait(timeout=20)
            print((root/'store-apply-product.log').read_text(),end='')
            raise RuntimeError(f'No observed exchange for the approved CLI, exit {result}')
        assert pending.is_file() and (directory/'intent.json').is_file()
        assert not (directory/'completed.json').exists()
        children=Path(f'/proc/{tracer.pid}/task/{tracer.pid}/children').read_text().split()
        pid,=map(int,children)
        exact=Path(f'/proc/{pid}/cmdline').read_bytes().rstrip(b'\0').split(b'\0')
        assert exact==[os.fsencode(x) for x in child_command]
        pidfd=os.pidfd_open(pid)
        try:
            signal.pidfd_send_signal(pidfd,signal.SIGKILL)
        finally:
            os.close(pidfd)
        result=tracer.wait(timeout=20)
        assert result in (137,-signal.SIGKILL)
finally:
    os.close(fd)
assert not (directory/'completed.json').exists() and pending.is_file()
assert not (directory/'replacement.save').exists()
intent=json.loads((directory/'intent.json').read_text())
current=target.stat()
assert current.st_ino!=before.st_ino
assert current.st_ino==intent['replacement']['inode']
assert sha256(target.read_bytes()).hexdigest()==intent['replacement']['sha256']
assert sha256((directory/'original.save').read_bytes()).hexdigest()==intent['original']['sha256']
before_result = subprocess.check_output([*command,'read',operation,namespace],text=True)
assert json.loads(before_result)['state']=='UNKNOWN'
def digest(path):
    return sha256(path.read_bytes()).hexdigest()
report=dict(operationId=operation,pid=pid,root=(root/'root').read_text().strip(),straceExit=result,
            approvedMutation='store.save atomic exchange',currentInode=current.st_ino,
            workingSha256=digest(target),archivedSha256=digest(directory/'original.save'),
            intentSha256=digest(directory/'intent.json'),pendingSha256=digest(pending),status='UNKNOWN')
(root/'store-unsettled.json').write_text(json.dumps(report,sort_keys=True)+'\n')
print(json.dumps(report,sort_keys=True))
