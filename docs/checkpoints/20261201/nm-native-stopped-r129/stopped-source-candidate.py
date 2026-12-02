"""Verify the installed Root command through an actual stop/restart cycle."""
import hashlib
import json
from pathlib import Path
import subprocess
from time import sleep
import uuid

helpers = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(helpers, 'typed writer procedure', 'exec'))
parent = json.loads(Path('prepare.raw').read_text())['result']
assert parent['operationId'] == HANDOVER
token = parent['confirmationToken']
program = '/usr/bin/yofc-management-agent'
root_group = ['/usr/sbin/runuser','--user','root','--group','kura-management','--']
argv = [*root_group, program, 'native-nm-startup']
expected_elf = Path('r129/elf.sha256').read_text().split()[0]
boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
ledger = ROOT/'firewall'/'boot-restore'
fences = [Path('/etc/kura')/path for path in ('firewall-owner-agent','network-owner-agent')]
protected = fences + [ROOT/'nm-ownership'/'transaction.json',ROOT/'nm-ownership'/'confirmed.json',
    ROOT/'nm-ownership'/f'{HANDOVER}.lease.json',ROOT/'firewall'/'imported-confirmed.json',
    ROOT/'nm'/'nat-confirmed.json',
    ROOT/'nm'/'history'/(Path('matrix-operation.id').read_text().strip()+'.receipt.json'),
    ledger/f'{boot}.receipt.json',ledger/f'{boot}.rebind.json']
profiles = {'lan':'secondary','wan':'wan','wan-b':'wan-b'}


def run(operation, phase='stopped-source', proof=token):
    return subprocess.run([*argv, operation, phase], input=json.dumps({'confirmationToken':proof}),
                          text=True,capture_output=True,timeout=60,check=False)


def reject(label, result, code):
    print(label,result.returncode,result.stderr.strip(),flush=True)
    assert result.returncode == 1 and not result.stdout and code in result.stderr


def observe():
    r=run(HANDOVER)
    if r.returncode:
        print('Stopped source product error',r.returncode,r.stderr.strip(),flush=True)
    assert r.returncode == 0
    data=json.loads(r.stdout)
    assert data['operationId']==HANDOVER and data['state']=='STOPPED_SOURCE_VERIFIED'
    assert data['physicalEpoch']['bootId']==boot and data['revision']>0
    for item in ('sourceDigest','cohortDigest','runtimeSha256'):
        assert re.fullmatch('[0-9a-f]{64}',data[item])
    assert data['ownerGrant'] is False and data['kernelEffect'] is False
    return data

def unit(name, prop='MainPID'):
    return output('systemctl','show','-P',prop,name)

def stable():
    return [(str(p),p.stat().st_dev,p.stat().st_ino,hashlib.sha256(p.read_bytes()).hexdigest()) for p in protected]

def network():
    primary_unchanged()
    for role, file in profiles.items():
        dev=Path(file).read_text().strip()
        assert output('nmcli','-g','GENERAL.CON-UUID','device','show',dev)==Path(role+'.profile').read_text().strip()
    assert output('busctl','--system','get-property','org.freedesktop.NetworkManager',
        '/org/freedesktop/NetworkManager','org.freedesktop.NetworkManager','Checkpoints')=='ao 0'
    assert not (ROOT/'nm'/'transaction.json').exists() and not (ROOT/'firewall'/'transaction.json').exists()

def nat_table():
    return output('nft','-j','-a','-p','list','table','inet','yofc_nm')

for _ in range(45):
    reply=local('agent.status',None)['result']
    if reply.get('kuraAvailable') and reply.get('agentAvailable'):
        break
    sleep(1)
assert reply.get('kuraAvailable') and reply.get('agentAvailable'), reply
assert local('remote.status',None)['result']['enabled'] is False
agent = unit('kura-management-agent-v2.service')
nm = unit('NetworkManager.service')
before_main = unit('kura.service')
assert all(int(v)>1 for v in (agent,nm,before_main))
assert hashlib.sha256(Path(f'/proc/{agent}/exe').read_bytes()).hexdigest()==expected_elf
status={row.split(':',1)[0]:row.split(':',1)[1].strip() for row in Path(f'/proc/{agent}/status').read_text().splitlines() if ':' in row}
assert status['Uid'].split()[0] != '0' and status['CapEff']=='0000000000000000' and status['NoNewPrivs']=='1'
network()
original = run(HANDOVER,'original')
assert original.returncode == 0 and json.loads(original.stdout)['state']=='COMMITTED'
proofs = stable()
nat = nat_table()
reject('live Core gate',run(HANDOVER),'CONFLICT')
reject('wrong operation',run(str(uuid.uuid4())),'FORBIDDEN')
reject('wrong token',run(HANDOVER,proof='0'*32),'FORBIDDEN')
nonroot=subprocess.run(['/usr/sbin/runuser','--user','kura-management-agent','--',program,'native-nm-startup',HANDOVER,'stopped-source'],
                       input='{}',text=True,capture_output=True,timeout=10,check=False)
reject('nonroot gate',nonroot,'FORBIDDEN')
assert stable()==proofs and nat_table()==nat
subprocess.run(['systemctl','stop','kura.service'],check=True,timeout=90)
assert unit('kura.service')=='0' and unit('kura.service','ActiveState')=='inactive'
assert unit('NetworkManager.service')==nm and unit('kura-management-agent-v2.service')==agent
first=observe()
print('First stopped-source result',json.dumps(first,sort_keys=True),flush=True)
assert observe()==first
print('Repeated stopped-source result identical',flush=True)
assert run(HANDOVER,'original').stdout==original.stdout
assert stable()==proofs and nat_table()==nat
network()
print('Original receipt, file identity, fences, current NAT and NM profiles unchanged',flush=True)
subprocess.run(['systemctl','start','kura.service'],check=True,timeout=90)
for _ in range(40):
    reply=local('agent.status',None)['result']
    if reply.get('kuraAvailable'):
        break
    sleep(1)
assert reply.get('kuraAvailable')
main=unit('kura.service')
assert int(main)>1 and main != before_main
assert Path(f'/proc/{main}/fd/9').readlink()==Path('/run/kura-key-service/writers/lease.lock')
assert local('network.nm.writer.review', {'handoverOperationId':HANDOVER})['result']['ownership']=='CURRENT_CORE_VERIFIED'
assert stable()==proofs and nat_table()==nat
network()
print('Legal Core restarted with original FD9 and original read-only proofs intact',before_main,'->',main,flush=True)
