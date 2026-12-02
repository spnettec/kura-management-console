"""Read the purged guest and compare the surviving Agent with its original DEB."""
import hashlib
from pathlib import Path
import os
import socket
import stat
import subprocess
import tarfile

def output(*args):
    return subprocess.check_output(args,text=True).strip()

assert os.getuid()==0 and socket.gethostname()=='yofc-nm-broker-r142-20261203'
assert (Path('/').stat().st_dev,Path('/').stat().st_ino)==(191,11723402)
assert output('dpkg','--audit')==''
assert output('systemctl','is-active','kura-management-agent-v2','NetworkManager')=='active\nactive'
deb=Path('/srv/r142/agent.deb')
with deb.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='1c3a6f466ef3575319d4346b5c3eac479a736aa9eddf1291b8dba12775150431'
excluded={Path('/usr/share/doc/kura-management-agent',n) for n in ['agent.env.example','core-snapshot-validator.json.example','network.conf.example','recovery.conf.example','system-control.json.example']}
assert any('path-exclude /usr/share/doc/*' in p.read_text().splitlines() for p in Path('/etc/dpkg/dpkg.cfg.d').iterdir() if p.is_file())
missing=set()
checked={}
with subprocess.Popen(['dpkg-deb','--fsys-tarfile',deb],stdout=subprocess.PIPE) as proc:
    with tarfile.open(fileobj=proc.stdout,mode='r|') as tar:
        for m in tar:
            p=Path('/')/m.name.removeprefix('./')
            if m.isdir(): continue
            assert m.isfile() and '..' not in p.parts
            if p in excluded and not p.exists():
                missing.add(p)
                continue
            s=p.lstat()
            assert stat.S_ISREG(s.st_mode) and s.st_uid==m.uid and s.st_gid==m.gid and stat.S_IMODE(s.st_mode)==m.mode,p
            with p.open('rb') as f:
                actual=hashlib.file_digest(f,'sha256').hexdigest()
            assert actual==hashlib.file_digest(tar.extractfile(m),'sha256').hexdigest(),p
            checked[p]=actual
    proc.stdout.read()
    assert proc.wait()==0
assert missing==excluded
pid=int(output('systemctl','show','-P','MainPID','kura-management-agent-v2'))
exe=Path(f'/proc/{pid}/exe')
as_service = ('setpriv','--reuid=kura-management-agent','--regid=kura-management','--clear-groups')
installed = Path('/usr/bin/yofc-management-agent')
assert output(*as_service,'readlink',str(exe))==str(installed)
assert output(*as_service,'sha256sum',str(exe)).split()[0]==checked[installed]
assert int(output('systemctl','show','-P','MainPID','kura-management-agent-v2'))==pid
print('package-owned Agent bytes, uid, gid and modes verified:',len(checked))
print('profile-excluded doc examples:',len(missing))
print('live ELF SHA-256:',checked[installed])
print('dpkg audit clean; Agent and NetworkManager active')
