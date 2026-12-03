"""Inspect old raw materials and the new generation without issuing a write."""
import grp
import hashlib
import json
from pathlib import Path
import subprocess

base = Path('/srv/yofc-r229')
here = base / 'r234-gate-fix'
root = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == here
assert (base / 'root').read_text().strip() == subprocess.check_output(['stat', '-c', '%d:%i', '/'], text=True).strip()
assert (base / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
old = (base / 'operation.id').read_text().strip()
new = (here / 'operation.id').read_text().strip()
assert old != new
archive = root / 'nm-owner-history' / old
for line in (base / 'r234/retained-before.sha256').read_text().splitlines():
    expected, name = line.split('  ', 1)
    path = Path(name)
    relative = path.relative_to(root) if path.is_relative_to(root) else None
    if relative and (relative.parts[0] in {'firewall', 'nm-template', 'nm-ownership'}
                     or str(relative) == 'nm/nat-confirmed.json'):
        path = archive / relative
    if path == Path('/etc/kura-startup/nm-owner.jvm.args') and hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        path = path.with_name(f'.{path.name}.nm-before-{new}')
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == expected, path
    print(path, 'OK')

token = json.loads((base / 'prepare.raw').read_bytes())['result']['confirmationToken']
actor = ['/usr/bin/yofc-management-agent', 'native-nm-startup', old, 'handback-release-original',
         (base / 'matrix-operation.id').read_text().strip(), (base / 'restore.id').read_text().strip()]
result = subprocess.run(actor, input=json.dumps({'confirmationToken': token}).encode(), capture_output=True,
                        group=grp.getgrnam('kura-management').gr_gid, timeout=40)
assert result.returncode == 0, result.stderr.decode()
assert json.loads(result.stdout) == json.loads((base / 'r232/apply.json').read_bytes())
print('Original released result remains readable under post-archive active slot', old)

source = (base / 'commissioning-probe.py').read_text().split('from time import sleep')[0]
exec(compile(source, 'commissioning socket', 'exec'))
status = call('network.nm.writer.handover', {'action':'original','operationId':new})
print('New current operation', new, status.get('result', {}).get('state',status.get('error')))
if status.get('result', {}).get('state') == 'COMMITTED':
    live = call('network.nm.writer.review', {'handoverOperationId':new})
    assert live.get('result', {}).get('ownership') == 'CURRENT_CORE_VERIFIED', live.get('error')
    print('New ownership verified with the actual registered Core cohort', new)
    for name in ['network-owner-agent', 'firewall-owner-agent']:
        marker = json.loads((Path('/etc/kura')/name).read_bytes())
        assert marker['operationId'] == new
        print('New system fence', name, marker['operationId'])
    old_pointer = json.loads((archive/'nm-ownership'/'confirmed.json').read_bytes())
    new_pointer = json.loads((root/'nm-ownership'/'confirmed.json').read_bytes())
    assert old_pointer['leaseSha256'] != new_pointer['leaseSha256']
    print('Old archived lease SHA-256', old_pointer['leaseSha256'])
    print('New active lease SHA-256', new_pointer['leaseSha256'])
