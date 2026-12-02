from pathlib import Path
import fcntl, hashlib, json, os, subprocess as sp, sys
phase,scope=sys.argv[1:]
def system(*args):return sp.check_output(['systemctl',*args],text=True).strip()
def snapshot():
    units=['kura-management-nm-observer.socket','kura-management-nm-writer.socket','kura-management-nm-firewall-boot.service','NetworkManager.service','kura-management-agent-v2.service']
    return {u:system('show','-p','ActiveState,UnitFileState,InvocationID,MainPID',u) for u in units}
root=Path('/var/lib/kura-management-nm-writer' if scope=='writer' else '/var/lib/kura-management-agent-runtime')
path=root/'system-change.lock'
fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW|os.O_CREAT,0o600)
# Create the first lock under its production identity when the writer has not used it yet.
import grp
if scope=='writer':os.fchown(fd,0,grp.getgrnam('kura-management').gr_gid)
else:assert os.fstat(fd).st_uid==root.stat().st_uid
fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
baseline=snapshot()
lock=os.fstat(fd)
rc=sp.run(['dpkg','--remove','kura-management-nm-observer'],capture_output=True,text=True)
print(rc.stdout,rc.stderr,'dpkg exit',rc.returncode,flush=True)
after=snapshot()
status=sp.check_output(['dpkg-query','-W','-f','${Status}','kura-management-nm-observer'],text=True)
print('status',status,'scope',scope,'original lock',lock.st_dev,lock.st_ino,'services unchanged',baseline==after,flush=True)
assert os.fstat(fd).st_ino==path.stat().st_ino
print(json.dumps(after,sort_keys=True),flush=True)
assert rc.returncode!=0 and status.endswith(' installed') and after==baseline, 'in-flight maintenance must preserve the installed companion and its running services'
