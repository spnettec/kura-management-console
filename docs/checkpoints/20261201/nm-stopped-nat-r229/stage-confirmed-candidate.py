"""Stage the archived single-address candidate for later original-ID continuation."""
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import uuid
from xml.etree import ElementTree as ET

base=Path('/srv/yofc-r229')
home=Path('/opt/eclipse/kura')
snapshots=home/'user/snapshots'
assert Path.cwd()==base and socket.gethostname()=='yofc-nm-handback-publication-r229-20261204'
assert Path('root').read_text().strip()==subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert Path('boot.id').read_bytes()==Path('/proc/sys/kernel/random/boot_id').read_bytes()
assert subprocess.check_output(['systemctl','show','-P','MainPID','kura.service'],text=True).strip()=='0'
parent=Path('operation.id').read_text().strip()
matrix=Path('matrix-operation.id').read_text().strip()
archive=Path('/var/lib/kura-management-nm-writer/nm/history')
receipt=json.loads((archive/f'{matrix}.receipt.json').read_bytes())
assert receipt['state']=='COMMITTED' and receipt['operationId']==matrix
ns='{http://eurotech.com/esf/2.0}'
field='net.interface.y229edit.config.ip4.address'

def sha(value): return hashlib.sha256(value).hexdigest()
def snapshot_number(p): return int(p.name[9:-4])
def catalog():
    return {p.name:(p.stat().st_dev,p.stat().st_ino,sha(p.read_bytes())) for p in snapshots.glob('snapshot_*.xml')}

def invoke(*args, data=None):
    proc=subprocess.run(['/usr/bin/python3','-I','-B',str(home/'bin/kura_key_service.py'),'--recovery-input',*args],
                        input=data,capture_output=True,timeout=145,check=False)
    print('Core',args[:2],'exit',proc.returncode,flush=True)
    if proc.returncode:
        print(proc.stderr.decode(errors='replace').strip(),flush=True)
        raise SystemExit(proc.returncode)
    return json.loads(proc.stdout)

def xml(raw):
    assert b'<!DOCTYPE' not in raw.upper()
    return ET.fromstring(raw, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True,insert_pis=True)))

original=catalog()
old=max(snapshots.glob('snapshot_*.xml'),key=snapshot_number)
raw=old.read_bytes()
assert raw.lstrip().startswith(b'<')
parsed=xml(raw)
properties,=(cfg.find(ns+'properties') for cfg in parsed.findall(ns+'configuration')
              if cfg.get('pid')=='org.eclipse.kura.net.admin.NetworkConfigurationService')
prop,=(p for p in properties.findall(ns+'property') if p.get('name')==field)
assert prop.get('array')=='false' and prop.get('encrypted')=='false'
leaf,=prop.findall(ns+'value')
assert leaf.text=='203.0.113.1'
leaf.text='203.0.113.3'
needle=re.escape(field.encode())
pattern=rb'(<esf:property\b[^>]*\bname="'+needle+rb'"[^>]*>\s*<esf:value>)203\.0\.113\.1(</esf:value>)'
new,count=re.subn(pattern,lambda m:m[1]+b'203.0.113.3'+m[2],raw)
assert count==1 and ET.tostring(parsed)==ET.tostring(xml(new))
candidate=base/'handback-candidate.xml'
with candidate.open('xb') as file: file.write(new)
assert candidate.stat().st_mode & 0o777 == 0o600
with Path('restore.id').open('x') as file:
    restore='rec-'+str(uuid.uuid4()); file.write(restore+'\n')
print('Original ordinary snapshot',old.name,sha(raw),'candidate',sha(new),'restore',restore)
sys.path.insert(0,str((home/'bin').resolve(strict=True)))
import kura_key_service as protocol
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as peer:
    peer.settimeout(25);peer.connect(protocol.SOCKET)
    assert protocol.peer(peer)[1]==0
    protocol.send_frame(peer,{'schema':1,'action':'core-validation-info'})
    peer.shutdown(socket.SHUT_WR)
    info=protocol.decode(protocol.read_frame(peer))
    assert not peer.recv(1) and info.get('state')=='CORE_CREDENTIALS_READY',info.get('error')
mode='logical-v1' if parsed.get('passwordEncoding')=='BASE64_LOGICAL_V1' else 'authenticated'
assert invoke('original',restore)['state']=='RECOVERY_INPUT_ABSENT'
staged=invoke('stage',restore,str(candidate),sha(new),'plain',mode,info['bindingSha256'])
assert staged['state']=='RECOVERY_INPUT_STAGED' and staged['snapshotSha256']==sha(new)
assert invoke('prepare-main',restore)['state']=='MAIN_LAUNCH_PREPARED'
assert invoke('inspect-main',restore)['state']=='MAIN_LAUNCH_PREPARED'
assert catalog()==original

import kura_nm_handback
intent=json.loads((archive/f'{matrix}.profile.intent.json').read_bytes())
assert kura_nm_handback.require_projection(raw,new,intent)==[field]
print('Installed projection verified one archived address change',field,'original snapshots',len(original))
for filename,(device,inode,checksum) in sorted(original.items()):
    print(f'{checksum}  {snapshots/filename}')
