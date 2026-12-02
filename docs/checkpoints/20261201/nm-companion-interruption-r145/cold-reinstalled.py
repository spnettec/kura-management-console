from observe import *
assert socket.gethostname()==NAME
initial=json.loads((BASE/'before.json').read_bytes())
installed=json.loads((BASE/'reinstalled.json').read_bytes())
ready=json.loads(run('/usr/sbin/kura-agent-setup','inspect'))
op=json.loads(Path(FILES[1]).read_bytes())['operationId']
assert ready['initializationId']==op and ready['readiness']=='READY'
data=snapshot()
check_files(data,initial);check_units(data,'inactive','disabled')
assert data['pkg']==initial['pkg'] and data['services'][BOOT]['UnitFileState']=='disabled'
for n in (AGENT,NM):
    assert data['services'][n]['ActiveState']=='active' and data['services'][n]['InvocationID']!=installed['services'][n]['InvocationID']
for name in ('/run/kura-management-nm-observer.sock','/run/kura-management-nm-writer.sock'):
    assert not os.path.lexists(name)
assert run('dpkg','--audit')==''
save('cold-reinstalled',data)
print('second PID 1 restart: same original initialization',op,'both broker sockets inactive and disabled; Agent and NetworkManager active')
