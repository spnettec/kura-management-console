import grp, hashlib, json, os, socket, subprocess as sp, sys, uuid
from pathlib import Path
assert socket.gethostname()=='yofc-nm-remove-r144b-current'
root=Path('/var/lib/kura-management-nm-writer')
op=str(uuid.UUID(sys.argv[1]))
assert len(sys.argv)==8
for i,path in enumerate((root/'nm/transaction.json',root/'nm/intents'/(op+'.json'),root/'system-change.lock')):
    assert (path.stat().st_ino,hashlib.sha256(path.read_bytes()).hexdigest())==(int(sys.argv[2+i*2]),sys.argv[3+i*2])
    print(path.name,path.stat().st_ino,sys.argv[3+i*2])
state=json.loads(sp.check_output(['setpriv','--regid='+str(grp.getgrnam('kura-management').gr_gid),'--clear-groups',
    '/usr/bin/yofc-management-agent','inspect-native-nm-writer-maintenance']))
assert state=={'networkManager':'PENDING','nmOwnership':'ABSENT'}
assert json.loads((root/'nm/transaction.json').read_text())['operationId']==op
pkg=sp.check_output(['dpkg-query','-W','-f','${Status}','kura-management-nm-observer'],text=True)
assert pkg.endswith(' installed')
sp.run(['systemctl','is-active','NetworkManager','kura-management-agent-v2','kura-management-nm-observer.socket','kura-management-nm-writer.socket'],check=True)
print('read-only cold inspection',op,state,pkg)
