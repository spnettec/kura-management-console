import json,os,stat,sys,hashlib
from pathlib import Path
base=Path('/var/lib/kura-management-nm-writer')
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==sys.argv[1]
op='bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233'
record,=base.rglob(op+'.startup-files-intent.json')
print('original startup intent',hashlib.sha256(record.read_bytes()).hexdigest())
for step in json.loads(record.read_bytes())['steps']:
    parent=step['parent']; p=Path(parent['path']); s=p.lstat()
    target=Path(step['path'])
    print(step['action'],p,'archived',parent['device'],parent['inode'],'observed',s.st_dev,s.st_ino,'target present',target.exists(),'leaf',target.name)
print('handback journal exists',(Path('/var/lib/kura-key-service/nm-handbacks')/op).exists())
