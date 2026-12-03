"""Exercise one new delegated NM transaction under the recommissioned lease."""
import hashlib
from pathlib import Path
import subprocess

base = Path('/srv/yofc-r229')
here = base/'r235'
root = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == here
assert (base/'root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert (base/'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
source = (base/'commissioning-probe.py').read_text().split('from time import sleep')[0]
exec(compile(source,'local native writer socket','exec'))
owner = (base/'r234-gate-fix/operation.id').read_text().strip()
previous = (base/'operation.id').read_text().strip()
archive = root/'nm-owner-history'/previous
archive_digest = hashlib.sha256((archive/'complete.json').read_bytes()).hexdigest()
published = Path('/opt/eclipse/kura/user/snapshots/snapshot_1796320286122.xml')
published_digest = hashlib.sha256(published.read_bytes()).hexdigest()
interface = 'y229edit'


def run(*args):
    return subprocess.check_output(args,text=True,timeout=30).strip()


def action(phase, **params):
    reply = call('network.nm.writer.execute',{'handoverOperationId':owner,'command':{'action':phase,**params}})
    with Path(f'rollback-{phase}.raw').open('x') as out:
        json.dump(reply,out)
    assert 'result' in reply,(phase,reply.get('error'))
    result = reply['result']
    print(phase,{key:result[key] for key in ('state','operationId','sourceDigest','candidateDigest') if key in result},flush=True)
    return result


def addresses():
    return (run('nmcli','-g','ipv4.addresses','connection','show',profile),
            run('nmcli','-g','IP4.ADDRESS','device','show',interface))


def checkpoints():
    return run('busctl','--system','get-property','org.freedesktop.NetworkManager','/org/freedesktop/NetworkManager',
               'org.freedesktop.NetworkManager','Checkpoints')


profile = run('nmcli','-g','GENERAL.CON-UUID','device','show',interface)
assert profile == 'f50f892a-78c7-477f-bdcd-9f54e0dae7c4'
assert addresses()==('203.0.113.3/24','203.0.113.3/24') and checkpoints()=='ao 0'
assert not (root/'nm/transaction.json').exists()
source = action('source')
roles = source['roleObservation']['roles']['interfaces']
lan, = (r['id'] for r in roles if r['ipv4Status']=='netIPv4StatusEnabledLAN' and r['natEnabled'] is True)
wan, = (r['id'] for r in roles if r['ipv4Status']=='netIPv4StatusEnabledWAN')
assert (lan,wan)==('y229lan4','y229wan')
assert run('nmcli','-g','ipv4.gateway','connection','show',profile) in ('','--')
assert run('nmcli','-g','ipv4.dns','connection','show',profile) in ('','--')
flag = lambda name: run('nmcli','-g',f'ipv4.{name}','connection','show',profile)=='yes'
proposed = action('prepare',proposal={'sourceDigest':source['sourceDigest'],'confirmSeconds':110,
    'nat':{'schemaVersion':2,'pairs':[{'lan':lan,'wan':wan}]},'changes':[
    {'interface':interface,'ipv4':{'method':'manual','addresses':[{'address':'203.0.113.4','prefix':24}],
    'gateway':None,'dns':[],'ignoreAutoDns':flag('ignore-auto-dns'),'ignoreAutoRoutes':flag('ignore-auto-routes'),
    'wanPriority':None}}]})
assert proposed['state']=='PREPARED'
operation = proposed['operationId']
Path('rollback-operation.id').open('x').write(operation+'\n')
assert action('apply',operationId=operation)['state']=='WAIT_CONFIRM'
try:
    assert checkpoints().startswith('ao 1 ') and addresses()==('203.0.113.4/24','203.0.113.4/24')
    print(run('ip','netns','exec','r229-v4','busybox','arping','-c','1','-w','3','-I','edit238','203.0.113.4'))
finally:
    assert action('rollback',operationId=operation,token=proposed['token'])['state']=='ROLLED_BACK'
assert checkpoints()=='ao 0' and addresses()==('203.0.113.3/24','203.0.113.3/24')
assert run('nmcli','-g','GENERAL.CON-UUID','device','show',interface)==profile
print(run('ip','netns','exec','r229-v4','busybox','arping','-c','1','-w','3','-I','edit238','203.0.113.3'))
action('archive',operationId=operation)
receipt = root/'nm/history'/f'{operation}.receipt.json'
assert json.loads(receipt.read_text())['state']=='ROLLED_BACK'
archived = root/'nm/history'/f'{operation}.journal.json'
assert json.loads(archived.read_text())['delegationBinding']['operationId']==owner
assert hashlib.sha256((archive/'complete.json').read_bytes()).hexdigest()==archive_digest
assert hashlib.sha256(published.read_bytes()).hexdigest()==published_digest
print('New active lease rolled back and archived its transaction',operation,'old owner and published snapshot retained',flush=True)
