#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
test "$(stat -c '%d:%i' /)" = 2050:2
test "$(stat -c '%d:%i' /var/lib/kura-management-nm-writer)" = 2050:2884301
test "$(sha256sum /etc/machine-id | awk '{print $1}')" = "$1"
test "$(cat /proc/sys/kernel/random/boot_id)" = "$2"
cd /srv/yofc-r128
sha256sum --strict -c evidence/cold-original.sha256
test "$(cat operation.id)" = dd550f7f-6ca7-4fbd-97a3-ee8b456aaeb0
test "$(cat matrix-operation.id)" = ccac49d2-b2b7-4b33-a27a-1157ef590ebe
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
python3 -B - <<'PY'
import hashlib
import json
from pathlib import Path
from time import sleep
import subprocess
import uuid

content=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(content,'bounded control API','exec'))
profiles = {'lan':'secondary','wan':'wan','wan-b':'wan-b'}
root = ROOT
assert local('remote.status', None)['result']['enabled'] is False
for delay in range(50):
    status = local('agent.status', None)['result']
    if status.get('agentAvailable') and status.get('kuraAvailable'):
        break
    sleep(1)
else:
    raise AssertionError('registered Core not available')
parent = json.loads(Path('prepare.raw').read_text())['result']
token = parent['confirmationToken']
cli = ['/usr/sbin/runuser','--user','root','--group','kura-management','--',
       '/usr/bin/yofc-management-agent','native-nm-startup']
fw = ['/usr/sbin/runuser','--user','root','--group','kura-management','--',
      '/usr/bin/yofc-management-agent','native-nm-firewall-boot']
review = {'handoverOperationId':HANDOVER}
source = {**review,'command':{'action':'source'}}

def unit(service, prop='MainPID'):
    return output('systemctl', 'show', '-P', prop, service)

def startup(operation, proof):
    return subprocess.run([*cli, operation, 'original'],input=json.dumps({'confirmationToken':proof}),
                          capture_output=True,text=True,timeout=30,check=False)

def original():
    r=startup(HANDOVER,token)
    assert r.returncode==0, r.stderr
    j=json.loads(r.stdout)
    assert j['operationId']==HANDOVER and j['state']=='COMMITTED' and j['startup']['state']=='STARTUP_VERIFIED'
    return r.stdout

def physical():
    out=output('nft','-j','-a','-p','list','table','inet','yofc_nm')
    return hashlib.sha256(out.encode()).hexdigest()

def stable_files():
    expected = (root/'nm-ownership'/f'{HANDOVER}.lease.json',root/'nm-ownership'/'transaction.json',
        root/'nm-ownership'/'confirmed.json',root/'firewall'/'imported-confirmed.json',root/'nm'/'nat-confirmed.json',
        root/'nm'/'history'/(Path('matrix-operation.id').read_text().strip()+'.receipt.json'),
        Path('/etc/kura/firewall-owner-agent'),Path('/etc/kura/network-owner-agent'))
    return {str(p): (p.stat().st_dev,p.stat().st_ino,hashlib.sha256(p.read_bytes()).hexdigest()) for p in expected}

def network():
    primary_unchanged()
    assert output('busctl','--system','get-property','org.freedesktop.NetworkManager',
        '/org/freedesktop/NetworkManager','org.freedesktop.NetworkManager','Checkpoints')=='ao 0'
    for role, file in profiles.items():
        iface=Path(file).read_text().strip()
        assert output('nmcli','-g','GENERAL.CON-UUID','device','show',iface)==Path(role+'.profile').read_text().strip()
    assert not (root/'nm'/'transaction.json').exists()
    assert not (root/'firewall'/'transaction.json').exists()

network()
assert json.loads(output(*fw,'check-core'))['state']=='REBOUND'
initial=unit('kura.service')
agent=unit('kura-management-agent-v2.service')
nm=unit('NetworkManager.service')
assert min(map(int, (initial,agent,nm))) > 1
assert Path(f'/proc/{initial}/fd/9').readlink()==Path('/run/kura-key-service/writers/lease.lock')
assert local('network.nm.writer.review',review)['result']['ownership']=='CURRENT_CORE_VERIFIED'
assert 'result' in local('network.nm.writer.execute',source)
before=original()
files=stable_files()
kernel=physical()
print('Running reference:',initial,agent,nm,kernel,flush=True)
print('Tracked original receipts and fences:',json.dumps(files,sort_keys=True),flush=True)

subprocess.run(['systemctl','stop','kura.service'],check=True,timeout=90)
assert unit('kura.service')=='0' and unit('kura.service','ActiveState')=='inactive'
assert unit('kura-management-agent-v2.service')==agent and unit('NetworkManager.service')==nm
for delay in range(30):
    status=local('agent.status',None)['result']
    if not status.get('kuraAvailable'):
        break
    sleep(.5)
assert status.get('agentAvailable') and not status.get('kuraAvailable'), status
for method,params in (
    ('network.nm.writer.review',review),('network.nm.writer.execute',source),
    ('firewall.kura.imported.source.review',{'operationId':str(uuid.uuid4()),'expectedRevision':1,'sourceDigest':'0'*64})):
    result=local(method,params)
    assert 'error' in result, method
    print('Stopped call',method,result['error'],flush=True)
for label,id,bad in [('wrong-operation',str(uuid.uuid4()),token),('wrong-token',HANDOVER,'0'*32)]:
    r=startup(id,bad)
    assert r.returncode!=0 and not r.stdout and 'FORBIDDEN' in r.stderr
    print(label,'exit',r.returncode,'FORBIDDEN',flush=True)
assert original()==before
network()
assert stable_files()==files and physical()==kernel
print('Stopped original CLI COMMITTED / STARTUP_VERIFIED; original receipts, fences, installed NAT, and NM unchanged',flush=True)

subprocess.run(['systemctl','start','kura.service'],check=True,timeout=90)
for delay in range(30):
    reply=local('agent.status',None)['result']
    if reply.get('kuraAvailable'):
        break
    sleep(1)
assert reply.get('kuraAvailable'), reply
main=unit('kura.service')
assert int(main)>1 and main!=initial
assert Path(f'/proc/{main}/fd/9').readlink()==Path('/run/kura-key-service/writers/lease.lock')
assert local('network.nm.writer.review',review)['result']['ownership']=='CURRENT_CORE_VERIFIED'
assert stable_files()==files and physical()==kernel
network()
print('Original runtime restored',initial,'->',main,'and valid current owner observed',flush=True)
PY
