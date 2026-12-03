from pathlib import Path
import hashlib, json, subprocess

w=Path('/srv/yofc-r214')
s=Path('/').stat()
assert f'{s.st_dev}:{s.st_ino}'==(w/'root').read_text().strip()
assert hashlib.sha256(Path('/etc/machine-id').read_bytes()).hexdigest()==(w/'machine.sha256').read_text().split()[0]
row=json.loads((w/'snapshot-operation.json').read_text())
path=Path(row['path'])
snapshot=path.stem.split('_')[1]
ns=json.loads((w/'publish-admission.json').read_text())['namespaceSha256']
cmd=['python3','-I','-B','/opt/eclipse/kura/bin/kura_key_service.py','--snapshot-rewrap','read',row['operationId'],ns,snapshot]
actual=subprocess.run(cmd,capture_output=True,text=True)
assert actual.returncode==1 and actual.stderr.strip()=='NOT_FOUND'
assert not (Path('/var/lib/kura-snapshot-rewrap')/row['operationId']).exists()
data=path.read_bytes()
assert data.lstrip().startswith(b'<') and hashlib.sha256(data).hexdigest()==row['sourceSha256']
print(json.dumps({'operationId':row['operationId'],'sha256':row['sourceSha256'],
                  'snapshotId':snapshot,'encoding':'plain XML','read':'NOT_FOUND','readExit':1},sort_keys=True))
