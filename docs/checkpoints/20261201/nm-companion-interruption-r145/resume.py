from observe import *
import fcntl,struct,uuid

def local(method):
    request=dict(version=1,kind='request',requestId=str(uuid.uuid4()),method=method,params={})
    data=json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(8);c.connect('/run/kura-management-agent-runtime/control.sock')
        c.sendall(struct.pack('>I',len(data))+data)
        with c.makefile('rb') as stream:
            size,=struct.unpack('>I',stream.read(4));assert 0<size<=1048576
            reply=json.loads(stream.read(size))
    assert reply['requestId']==request['requestId'] and 'result' in reply, list(reply)
    return reply['result']

assert socket.gethostname()==NAME
before=json.loads((BASE/'before.json').read_bytes())
aborted=json.loads((BASE/'after-abort.json').read_bytes())
cold=snapshot();save('cold',cold)
assert not Path('/run/r145').exists()
assert cold['pkg']==aborted['pkg']
check_files(cold,before)
check_units(cold,'active','enabled')
for name in (AGENT,NM,*SOCKETS):
    assert cold['services'][name]['ActiveState']=='active'
    assert cold['services'][name]['InvocationID']!=before['services'][name]['InvocationID']
init=json.loads(Path(FILES[1]).read_bytes())['operationId']
native=json.loads(run('/usr/sbin/kura-agent-setup','inspect'))
assert native['initializationId']==init and native['readiness']=='READY'
assert local('agent.status')['agentAvailable'] and not local('remote.status')['enabled']
print('original initialization',init,'Agent ready, remote disabled; cold sockets active, still enabled',flush=True)
lock=Path('/var/lib/kura-management-nm-writer/system-change.lock')
ino=lock.stat().st_ino
with lock.open('rb') as stream:
    fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    p=sp.run(['dpkg','--remove',PKG],capture_output=True,text=True)
    print('busy continuation exit',p.returncode,p.stderr.strip(),flush=True)
    assert p.returncode==1 and 'Original writer NM writer is busy' in p.stderr
    denied=snapshot();save('busy-continuation',denied)
    check_files(denied,before);assert denied['services']==cold['services'] and denied['pkg']==cold['pkg']
sp.run(['dpkg','--remove',PKG],check=True)
removed=snapshot();save('removed',removed)
assert removed['pkg']=='deinstall ok config-files '+VERSION
check_files(removed,before);assert_services(removed,cold)
assert all(removed['services'][n]['LoadState']=='not-found' for n in (*SOCKETS,BOOT))
sp.run(['dpkg','--purge',PKG],check=True)
query=sp.run(['dpkg-query','-W','-f','${Status}',PKG],capture_output=True,text=True)
print('after purge dpkg-query',query.returncode,query.stdout,query.stderr,flush=True)
assert query.returncode==1 and not query.stdout
assert not Path('/usr/lib/kura-management-nm-observer/maintenance.py').exists()
assert all(identity(p)==before['files'][p] for p in FILES)
sp.run(['dpkg','-i','/srv/observer.deb'],check=True)
restored=snapshot();save('reinstalled',restored)
assert restored['pkg']==before['pkg']
check_units(restored,'inactive','disabled')
assert restored['services'][BOOT]['UnitFileState']=='disabled'
check_files(restored,before);assert_services(restored,cold)
assert lock.stat().st_ino==ino
assert run('dpkg','--audit')==''
assert local('agent.status')['agentAvailable'] and not local('remote.status')['enabled']
print('same-Root remove, independent purge, retained reinstall, package audit and live Agent local reads passed')
