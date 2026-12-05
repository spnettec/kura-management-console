"""R301: give the owned gateway's WAN an IPv6 address through the installed, delegated NM writer (typed ipv6 edit)."""
import json
from pathlib import Path
import socket
import subprocess
import uuid

base = Path('/srv/yofc-r297')
assert Path.cwd() == base and socket.gethostname() == 'yofc-nm-owned-r297-20261205'
assert Path('root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
Path('/proc/sys/kernel/random/boot_id').read_bytes() and Path('r301-boot.id').write_bytes(Path('/proc/sys/kernel/random/boot_id').read_bytes())
exec(compile(Path('commissioning-probe.py').read_text().split('from time import sleep')[0], 'local writer', 'exec'))
parent = Path('operation.id').read_text().strip()
assert call('network.nm.writer.review',{'handoverOperationId':parent}).get('result',{}).get('ownership') == 'CURRENT_CORE_VERIFIED'
interface = 'y289wan'
profile = subprocess.check_output(['nmcli','-g','GENERAL.CON-UUID','device','show',interface],text=True).strip()
assert uuid.UUID(profile)

def run(*args):
    return subprocess.check_output(args,text=True,timeout=30).strip()

def action(name,**data):
    value=call('network.nm.writer.execute',{'handoverOperationId':parent,'command':{'action':name,**data}})
    with Path(f'r301-ipv6-{name}.raw').open('x') as out:
        out.write(json.dumps(value)+'\n')
    assert 'result' in value,(name,value.get('error'))
    result=value['result']
    print(name,{key:result[key] for key in ('state','operationId','sourceDigest','candidateDigest') if key in result},flush=True)
    return result

def ipv6_fields():
    return (run('nmcli','-g','ipv6.method','connection','show',profile),
            run('nmcli','-g','ipv6.addresses','connection','show',profile),
            run('ip','-6','-o','addr','show','dev',interface,'scope','global'))

def checkpoints():
    return run('busctl','--system','get-property','org.freedesktop.NetworkManager','/org/freedesktop/NetworkManager',
               'org.freedesktop.NetworkManager','Checkpoints')

before=ipv6_fields(); print('before',before,flush=True)
assert before[0]=='disabled' and checkpoints()=='ao 0'
assert run('nmcli','-g','ipv4.addresses','connection','show',profile)=='198.51.100.1/24'
source=action('source')
selected, = (device for device in source['source']['devices'] if device['interface']==interface)
assert selected['activeProfile']['uuid']==profile
print('source device view',json.dumps({k:v for k,v in selected.items() if k!='activeProfile'},sort_keys=True)[:600],flush=True)
print('active profile view',json.dumps(selected['activeProfile'],sort_keys=True)[:900],flush=True)
roles=source['roleObservation']['roles']['interfaces']
lan, = (role['id'] for role in roles if role['ipv4Status']=='netIPv4StatusEnabledLAN' and role['natEnabled'] is True)
wan, = (role['id'] for role in roles if role['ipv4Status']=='netIPv4StatusEnabledWAN')
assert (lan,wan)==('y289lan4','y289wan')
matrix={'schemaVersion':2,'pairs':[{'lan':lan,'wan':wan}]}
proposed=action('prepare',proposal={'sourceDigest':source['sourceDigest'],'confirmSeconds':150,'nat':matrix,'changes':[
   {'interface':interface,'ipv6':{'method':'manual','addresses':[{'address':'2001:db8:237::1','prefix':64}],
    'gateway':None,'dns':[],'ignoreAutoDns':False,'ignoreAutoRoutes':False,'wanPriority':None}}
]})
assert proposed['state']=='PREPARED' and proposed['writeEnabled']
identity=str(uuid.UUID(proposed['operationId']))
with Path('r301-ipv6-operation.id').open('x') as out:
    out.write(identity+'\n')
assert action('apply',operationId=identity)['state']=='WAIT_CONFIRM'
assert checkpoints().startswith('ao 1 ')
during=ipv6_fields(); print('during',during,flush=True)
assert during[0]=='manual' and '2001:db8:237::1/64' in during[1] and '2001:db8:237::1/64' in during[2]
assert action('confirm',operationId=identity,token=proposed['token'])['state']=='COMMITTED'
assert checkpoints()=='ao 0'
action('archive',operationId=identity)
after=ipv6_fields(); print('after',after,flush=True)
assert run('nmcli','-g','GENERAL.CON-UUID','device','show',interface)==profile
assert after[0]=='manual' and '2001:db8:237::1/64' in after[1] and '2001:db8:237::1/64' in after[2]
assert run('nmcli','-g','ipv4.addresses','connection','show',profile)=='198.51.100.1/24'
print('upstream neighbor',run('ip','-n','r297-wan','-6','neigh','show','dev','upstream'),flush=True)
print('Original profile',profile,'confirmed IPv6',after[1],'v4 unchanged 198.51.100.1/24','matrix',identity,flush=True)
