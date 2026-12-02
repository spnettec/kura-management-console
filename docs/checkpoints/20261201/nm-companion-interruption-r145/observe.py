"""R145 snapshots, limited to public service states and file fingerprints."""
from pathlib import Path
import hashlib,json,os,socket,subprocess as sp

NAME='yofc-nm-removal-r145'
PKG='kura-management-nm-observer'
SOCKETS=('kura-management-nm-observer.socket','kura-management-nm-writer.socket')
BOOT='kura-management-nm-firewall-boot.service'
AGENT='kura-management-agent-v2.service'
NM='NetworkManager.service'
VERSION='0.1.0~r144.2.3846d5d-1'
BASE=Path('/srv/r145')
FILES=('/etc/machine-id','/var/lib/kura-management-agent-admin/initialization.json',
       '/etc/kura-management-agent-runtime/agent.env',
       '/var/lib/kura-management-agent-runtime/results.sqlite.plan-key',
       '/var/lib/kura-management-agent-runtime/remote-management.json')
def run(*cmd):return sp.check_output(cmd,text=True).strip()
def unit(name):
    keys='ActiveState,SubState,UnitFileState,LoadState,InvocationID,MainPID'
    return dict(row.split('=',1) for row in run('systemctl','show','-p',keys,name).splitlines())
def identity(p):
    s=os.stat(p,follow_symlinks=False)
    return [s.st_ino,s.st_mode,s.st_uid,s.st_gid,hashlib.sha256(Path(p).read_bytes()).hexdigest()]
def snapshot():
    assert socket.gethostname()==NAME
    return {'rootInode':os.stat('/').st_ino,'rootDevice':os.stat('/').st_dev,
       'files':{p:identity(p) for p in FILES},'services':{n:unit(n) for n in (*SOCKETS,BOOT,AGENT,NM)},
       'pkg':run('dpkg-query','-W','-f','${Status} ${Version}',PKG),
       'agentPkg':run('dpkg-query','-W','-f','${Status} ${Version}','kura-management-agent')}
def save(name,data):
    with (BASE/(name+'.json')).open('x') as f:json.dump(data,f,indent=2);f.write('\n')
    print(name, 'package',data.get('pkg',''),flush=True)
def check_files(data,original):
    assert data['files']==original['files'] and data['rootInode']==original['rootInode']
    assert data['agentPkg']==original['agentPkg']=='install ok installed '+VERSION
def assert_services(data,original):
    for n in (AGENT,NM):
        assert data['services'][n]==original['services'][n] and data['services'][n]['ActiveState']=='active'
def check_units(data,active,enabled):
    for n in SOCKETS:
        row=data['services'][n]
        assert row['ActiveState']==active and row['UnitFileState']==enabled,(n,row)
