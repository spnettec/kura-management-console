"""Run the installed original queries while Core is stopped and after it returns."""
import hashlib
import sys
from pathlib import Path
import subprocess
from time import sleep

base = Path('/srv/yofc-r229')
here = base / 'r235'
root = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == here
assert (base/'root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert (base/'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
phase = sys.argv[1]
assert phase in {'cold', 'live'}
source = (base/'commissioning-probe.py').read_text().split('from time import sleep')[0]
exec(compile(source,'local native writer socket','exec'))
archived = (base/'operation.id').read_text().strip()
current = (base/'r234-gate-fix/operation.id').read_text().strip()
assert archived != current
archive = root/'nm-owner-history'/archived
method = 'network.nm.writer.handover'


def inventory():
    paths = list(root.rglob('*'))
    paths += [
        Path('/etc/kura/network-owner-agent'), Path('/etc/kura/firewall-owner-agent'),
        Path('/opt/eclipse/kura/framework/network-owner-agent'), Path('/opt/eclipse/kura/framework/firewall-owner-agent'),
        Path('/etc/kura-startup/nm-owner.jvm.args'),
        Path('/opt/eclipse/kura/user/snapshots/snapshot_1796320286122.xml'),
    ]
    result = {}
    for path in paths:
        assert not path.is_symlink()
        meta = path.stat()
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        result[str(path)] = (meta.st_dev, meta.st_ino, meta.st_mode, digest)
    return result


def kernel():
    return subprocess.check_output(['nft','-j','-s','-a','-p','list','ruleset'])


for attempt in range(30):
    ready = call('agent.status')['result']['kuraAvailable']
    if ready is (phase == 'live'):
        break
    sleep(1)
assert ready is (phase == 'live')
main = subprocess.check_output(['systemctl','show','-P','MainPID','kura.service'],text=True).strip()
assert (main != '0') is (phase == 'live')
before, rules = inventory(), kernel()
print('Phase',phase,'Core available',ready,'Main',main,'original paths',len(before),flush=True)
old = call(method,{'action':'original','operationId':archived})
new = call(method,{'action':'original','operationId':current})
assert old['result'] == json.loads((archive/'complete.json').read_bytes()),old.get('error')
assert new['result']['state']=='COMMITTED' and new['result']['operationId']==current,new.get('error')
expected = json.loads((base/'r234-gate-fix/prepare.raw').read_bytes())['result']['confirmationToken']
assert new['result']['confirmationToken']==expected
print('Archived original',archived,old['result']['state'],old['result']['intentSha256'],flush=True)
print('Current original',current,new['result']['state'],flush=True)
unknown = '69feef14-8106-4238-aa41-de02ae86f8d5'
assert unknown not in {current,archived}
refusal = call(method,{'action':'original','operationId':unknown})
assert refusal == {'error':'FORBIDDEN'},refusal
print('Foreign original refused',unknown,refusal['error'])
safe = {k:v for k,v in new['result'].items() if k != 'confirmationToken'}
if phase == 'cold':
    with Path('cold-current.json').open('x') as output:
        json.dump(safe,output,sort_keys=True)
    actual = call('network.nm.writer.review',{'handoverOperationId':current})
    assert actual.get('error') in {'UNSUPPORTED','KURA_UNAVAILABLE'},actual
    print('Cold original grants no current write witness',actual['error'],flush=True)
else:
    assert safe == json.loads(Path('cold-current.json').read_bytes())
    for attempt in range(20):
        actual = call('network.nm.writer.review',{'handoverOperationId':current})
        if actual.get('result',{}).get('ownership') == 'CURRENT_CORE_VERIFIED':
            break
        sleep(1)
    assert actual.get('result',{}).get('ownership')=='CURRENT_CORE_VERIFIED',actual.get('error')
    assert call('network.nm.writer.review',{'handoverOperationId':archived})=={'error':'CONFLICT'}
    print('Current broker is verified and archived owner cannot lend its lease',flush=True)
assert inventory() == before and kernel() == rules
print('Queries preserve original file identities and exact kernel state',flush=True)
