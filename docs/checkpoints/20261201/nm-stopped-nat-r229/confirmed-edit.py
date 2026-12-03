"""Confirm one address change through the installed, delegated NM writer."""
import json
from pathlib import Path
import socket
import subprocess
import uuid

base = Path('/srv/yofc-r229')
writer = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == base and socket.gethostname() == 'yofc-nm-handback-publication-r229-20261204'
assert Path('root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert Path('boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 'local writer', 'exec'))
parent = Path('operation.id').read_text().strip()
assert call('network.nm.writer.review',{'handoverOperationId':parent}).get('result',{}).get('ownership') == 'CURRENT_CORE_VERIFIED'
interface = 'y229edit'
profile = subprocess.check_output(['nmcli','-g','GENERAL.CON-UUID','device','show',interface],text=True).strip()
assert uuid.UUID(profile)

def run(*args):
    return subprocess.check_output(args,text=True,timeout=30).strip()

def action(name,**data):
    value=call('network.nm.writer.execute',{'handoverOperationId':parent,'command':{'action':name,**data}})
    with Path(f'edit-with-nat-{name}.raw').open('x') as out:
        out.write(json.dumps(value)+'\n')
    assert 'result' in value,(name,value.get('error'))
    result=value['result']
    print(name,{key:result[key] for key in ('state','operationId','sourceDigest','candidateDigest') if key in result},flush=True)
    return result

def fields():
    return (run('nmcli','-g','ipv4.addresses','connection','show',profile),
            run('nmcli','-g','IP4.ADDRESS','device','show',interface))

def checkpoints():
    return run('busctl','--system','get-property','org.freedesktop.NetworkManager','/org/freedesktop/NetworkManager',
               'org.freedesktop.NetworkManager','Checkpoints')

assert fields() == ('203.0.113.1/24','203.0.113.1/24')
assert checkpoints() == 'ao 0'
print(run('ip','netns','exec','r229-v4','busybox','arping','-c','1','-w','3','-I','edit238','203.0.113.1'))
source=action('source')
selected, = (device for device in source['source']['devices'] if device['interface']==interface)
assert selected['activeProfile']['uuid']==profile and selected['activeProfile']['connectionType']=='vlan'
roles=source['roleObservation']['roles']['interfaces']
lan, = (role['id'] for role in roles if role['ipv4Status']=='netIPv4StatusEnabledLAN' and role['natEnabled'] is True)
wan, = (role['id'] for role in roles if role['ipv4Status']=='netIPv4StatusEnabledWAN')
assert (lan,wan)==('y229lan4','y229wan')
matrix={'schemaVersion':2,'pairs':[{'lan':lan,'wan':wan}]}
assert run('sysctl','-n','net.ipv4.ip_forward')=='1'
print('Authoritative NAT pair',lan,wan,flush=True)
# Keep explicit non-address values from the original NetworkManager profile.
assert run('nmcli','-g','ipv4.method','connection','show',profile)=='manual'
assert run('nmcli','-g','ipv4.gateway','connection','show',profile) in ('','--')
assert run('nmcli','-g','ipv4.dns','connection','show',profile) in ('','--')
flag=lambda name:run('nmcli','-g',f'ipv4.{name}','connection','show',profile)=='yes'
proposed=action('prepare',proposal={'sourceDigest':source['sourceDigest'],'confirmSeconds':90,'nat':matrix,'changes':[
   {'interface':interface,'ipv4':{'method':'manual','addresses':[{'address':'203.0.113.3','prefix':24}],
    'gateway':None,'dns':[],'ignoreAutoDns':flag('ignore-auto-dns'),'ignoreAutoRoutes':flag('ignore-auto-routes'),
    'wanPriority':None}}
]})
assert proposed['state']=='PREPARED' and proposed['writeEnabled']
identity=str(uuid.UUID(proposed['operationId']))
with Path('matrix-operation.id').open('x') as out:
    out.write(identity+'\n')
assert action('apply',operationId=identity)['state']=='WAIT_CONFIRM'
assert checkpoints().startswith('ao 1 ') and fields()==('203.0.113.3/24','203.0.113.3/24')
print(run('ip','netns','exec','r229-v4','busybox','arping','-c','1','-w','3','-I','edit238','203.0.113.3'))
assert action('confirm',operationId=identity,token=proposed['token'])['state']=='COMMITTED'
assert checkpoints()=='ao 0'
action('archive',operationId=identity)
assert run('nmcli','-g','GENERAL.CON-UUID','device','show',interface)==profile
assert fields()==('203.0.113.3/24','203.0.113.3/24')
receipt=writer/'nm/history'/f'{identity}.receipt.json'
assert json.loads(receipt.read_text())['state']=='COMMITTED'
confirmed=json.loads((writer/'nm/nat-confirmed.json').read_text())
assert confirmed['operationId']==identity and confirmed['nat']==matrix
print('Original profile',profile,'confirmed address',fields()[0],'matrix',identity,flush=True)
