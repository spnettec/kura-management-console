import hashlib,json,os,subprocess,sys
from pathlib import Path
from xml.etree import ElementTree
base=Path('/srv/yofc-r133')
root=Path('/var/lib/kura-management-nm-writer')
op=(base/'operation.id').read_text().strip()
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert op=='bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233' and boot==sys.argv[1]
assert (root.stat().st_dev,root.stat().st_ino)==(2050,2883592)
def read(name):return json.loads(name.read_bytes())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(*args):return subprocess.check_output(args,text=True).strip()
args=root/'nm-ownership'/f'{op}.startup-files-intent.json'
intent=read(args)
for step in intent['steps']:
    p=Path(step['path'])
    print('startup',step['action'],p,digest(p)==step['sha256'],p.stat().st_ino)
for unit in ['kura.service','kura-networking-shared-firewall-boot.service','kura-management-nm-firewall-boot.service','firewall.service']:
    print('unit',unit,run('systemctl','show','-P','ActiveState',unit),run('systemctl','show','-P','MainPID',unit),run('systemctl','show','-P','DropInPaths',unit))
snapdir=Path('/opt/eclipse/kura/user/snapshots')
snapshot=max(snapdir.glob('snapshot_*.xml'),key=lambda p:int(p.stem.split('_')[-1]))
tree=ElementTree.parse(snapshot)
for config in tree.getroot().iter():
    if config.get('pid')=='org.eclipse.kura.net.admin.NetworkConfigurationService':
        print('selected',snapshot.name,digest(snapshot),config.tag)
        props={el.get('name'):el.findtext('{*}value') for el in config.iter() if el.get('name')}
        for role,devfile in [('lan','secondary'),('wan','wan'),('wan-b','wan-b')]:
            dev=(base/devfile).read_text().strip()
            address=run('nmcli','-g','IP4.ADDRESS','dev','show',dev)
            ident=run('nmcli','-g','GENERAL.CON-UUID','dev','show',dev)
            print('interface',role,dev,ident,address,'kura',props.get(f'net.interface.{dev}.config.ip4.address'),props.get(f'net.interface.{dev}.config.ip4.prefix'))
        break
else: print('no plaintext NetworkConfigurationService; root tag',tree.getroot().tag)
for path in [Path('/etc/kura/network-owner-agent'),Path('/etc/kura/firewall-owner-agent')]:
    print('fence',path,digest(path),path.stat().st_ino)
print('source',op,boot,'current-inverse',read(root/'firewall'/f'retired-inverse-{boot}-receipt.json')['state'])
