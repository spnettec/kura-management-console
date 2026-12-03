from pathlib import Path
import hashlib, json, stat, subprocess

base=Path('/srv/yofc-r214')
s=Path('/').stat()
assert f'{s.st_dev}:{s.st_ino}'==(base/'root').read_text().strip()
assert hashlib.sha256(Path('/etc/machine-id').read_bytes()).hexdigest()==(base/'machine.sha256').read_text().split()[0]
first=json.loads((base/'baseline.json').read_text())
agent=subprocess.check_output(['systemctl','show','-p','MainPID','-p','InvocationID','kura-management-agent-v2'],text=True)
assert dict(line.split('=',1) for line in agent.splitlines())==first['agent']
request=json.loads(Path('/var/lib/kura-management-agent-admin/initialization.json').read_text())['operationId']
status=json.loads(subprocess.check_output(['python3','/usr/lib/kura-management-agent/runtime_setup.py','status','--request-id',request]))
assert (status['state'],status['currentReadiness'])==('APPLIED','READY')
print(json.dumps(status,sort_keys=True))
paths=[Path(n) for n in first['provider']]
plain=Path(first['snapshot'])
converted=plain.read_bytes()
assert converted.startswith(b'KURA2.')
converted_digest=hashlib.sha256(converted).hexdigest()
assert converted_digest!=first['snapshotSha256']
print(json.dumps({'snapshotPath':str(plain),'originalPlainSha256':first['snapshotSha256'],
                  'observedAfterFormatSwitch':converted_digest},sort_keys=True))
paths.append(plain)
for d,n in [(base,'provider-store-verified.json'),(base/'round2','provider-store-verified.json'),
            (base/'round2','snapshot-verified.json')]:
    row=json.loads((d/n).read_text())
    orig=Path(row['retained'])
    assert hashlib.sha256(orig.read_bytes()).hexdigest()==row['result']['originalSha256']
    assert orig.stat().st_uid==0 and stat.S_IMODE(orig.stat().st_mode)==0o400
    paths.extend([orig,orig.parent/'intent.json',orig.parent/'completed.json'])
    actual=Path(row['actual'])
    if d!=base:
        assert hashlib.sha256(actual.read_bytes()).hexdigest()==row['result']['currentSha256']
        paths.append(actual)
creds=Path('/etc/kura/credentials')
paths.extend(creds/n for n in ('kura_encryption_key','kura_encryption_keyring','key-generations.json'))
paths.extend(Path(n) for n in ('/etc/kura-management-runtime/agent.json',
                               '/var/lib/kura-management-agent-admin/initialization.json',
                               '/var/lib/kura-management-agent-runtime/remote-management.json'))
for folder in (base,base/'round2'):
    p=json.loads((folder/'publish-result.json').read_text())
    prepared=Path('/var/lib/kura-key-service/generations')/p['preparationId']
    paths.extend([prepared/'source-active-key',folder/'published-encrypted-backup.json'])
assert len(paths)==len(set(paths))==24
subprocess.run(['systemctl','stop','kura','kura-management-agent-v2','kura-key-recovery','r214-packages'],check=True)
with (base/'originals-cold.sha256').open('x') as out:
    for path in paths:
        line=f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path}'
        print(line)
        print(line,file=out)
