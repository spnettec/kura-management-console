"""Install a freshly generated synthetic coordinator plan into the disposable writer Root only."""
import grp, hashlib, json, os, socket, subprocess as sp, uuid
from pathlib import Path

assert socket.gethostname()=='yofc-nm-remove-r144b-current'
root=Path('/var/lib/kura-management-nm-writer')
stage=Path('/srv/r144-fixture')
original=root/'nm'
assert not original.exists() and not original.is_symlink()
group=grp.getgrnam('kura-management').gr_gid
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def fingerprint(path):
    st=path.lstat()
    return (st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode,st.st_ctime_ns,digest(path))
record=json.loads((stage/'transaction.json').read_bytes())
op=record['operationId']
assert str(uuid.UUID(op))==op and record['state']=='PREPARED'
intent=Path('intents')/(op+'.json')
assert digest(stage/intent)==record['intentSha256']
assert (root/'system-change.lock').stat().st_gid==group
temp=root/'.r144-new-nm'
temp.mkdir(mode=0o700)
(temp/'intents').mkdir(mode=0o700)
for p in (temp,temp/'intents'):os.chown(p,0,group)
for rel in (Path('transaction.json'),intent):
    p=temp/rel
    with p.open('xb') as f:
        os.fchmod(f.fileno(),0o600);os.fchown(f.fileno(),0,group)
        f.write((stage/rel).read_bytes());f.flush();os.fsync(f.fileno())
temp.rename(original)
def read():
    raw=sp.check_output(['setpriv','--regid='+str(group),'--clear-groups',
       '/usr/bin/yofc-management-agent','inspect-native-nm-writer-maintenance'])
    return json.loads(raw)
assert read()=={'networkManager':'PENDING','nmOwnership':'ABSENT'}
units=['kura-management-agent-v2.service','NetworkManager.service','kura-management-nm-writer.socket','kura-management-nm-observer.socket','kura-management-nm-firewall-boot.service']
def state():return sp.check_output(['systemctl','show','-p','UnitFileState,ActiveState,InvocationID,MainPID',*units])
before=state()
files=[original/'transaction.json',original/intent,root/'system-change.lock']
pins=[fingerprint(p) for p in files]
print('operation',op,'state',read(),'Root',root.stat().st_dev,root.stat().st_ino,flush=True)
for p,pin in zip(files,pins):print(p.name,'ino',pin[1],'sha256',pin[-1])
p=sp.run(['dpkg','--purge','kura-management-nm-observer'],text=True,capture_output=True)
print(p.stdout,p.stderr,'dpkg exit',p.returncode)
assert p.returncode!=0 and 'pending or unverified NetworkManager transaction' in p.stderr
assert sp.check_output(['dpkg-query','-W','-f','${Status}','kura-management-nm-observer']).endswith(b' installed')
assert read()=={'networkManager':'PENDING','nmOwnership':'ABSENT'}
assert state()==before and pins==[fingerprint(p) for p in files]
print('original intent, journal, lock, unit invocations and service PIDs retained')
