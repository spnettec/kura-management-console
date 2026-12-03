"""Use the one approved R231 plan in the original R229 Root."""
import grp
import hashlib
import json
from pathlib import Path
import subprocess

BASE = Path('/srv/yofc-r229')
WRITER = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == BASE / 'r232'
assert (BASE / 'root').read_text().strip() == subprocess.check_output(['stat', '-c', '%d:%i', '/'], text=True).strip()
assert (BASE / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
parent = (BASE / 'operation.id').read_text().strip()
matrix = (BASE / 'matrix-operation.id').read_text().strip()
restore = (BASE / 'restore.id').read_text().strip()
approval = json.loads((BASE / 'prepare.raw').read_bytes())['result']['confirmationToken']
wire = json.dumps({'confirmationToken': approval}).encode()
actor = ['/usr/bin/yofc-management-agent', 'native-nm-startup', parent]
plan = WRITER / 'nm-ownership' / f'{parent}.handback-release-plan.json'
digest = '00da3f973f75e63bbf8a3bc097fe91392022815dbae4abfa026483e59d95c353'
assert hashlib.sha256(plan.read_bytes()).hexdigest() == '4711d125dac3f8a3757d770363235983b1a58807a6cab5b1fa3e8bb72972c8be'


def call(phase, label, *extra):
    result = subprocess.run([*actor, phase, matrix, restore, *extra], input=wire, capture_output=True,
                            group=grp.getgrnam('kura-management').gr_gid, timeout=110)
    print(label, 'exit', result.returncode, flush=True)
    if result.stderr:
        print(result.stderr.decode().strip(), flush=True)
    if result.returncode == 0:
        data = json.loads(result.stdout)
        with Path(f'{label}.json').open('x') as stream:
            json.dump(data, stream, indent=2)
        return result.returncode, data
    return result.returncode, None


def kernel():
    return json.loads(subprocess.check_output(['nft', '-j', '-s', '-a', '-p', 'list', 'ruleset']))['nftables']


def automatic_nat(row):
    kind, body = next(iter(row.items()))
    return body.get('family') == 'inet' and body.get('name' if kind == 'table' else 'table') == 'yofc_nm'


def show_slots(review):
    for row in review['startupFiles']['retainedAgentFiles']:
        source = Path(row['path'])
        path = Path(row['retainAs'])
        observed = path.stat()
        assert observed.st_ino == row['image']['inode'] and observed.st_dev == row['image']['device']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['image']['sha256']
        if source.name != 'nm-owner.jvm.args':
            assert not source.exists()
        print(path, observed.st_ino, row['image']['sha256'])
    ordinary = review['startupFiles']['ordinaryArguments']
    current, backup = Path(ordinary['path']), Path(ordinary['copyFrom'])
    assert current.read_bytes() == backup.read_bytes()
    assert current.stat().st_ino != backup.stat().st_ino == ordinary['image']['inode']


before = kernel()
assert sum(automatic_nat(row) for row in before) == 3
assert any(row.get('rule', {}).get('chain') == 'postrouting-kura' for row in before)
rc, prepared = call('handback-release-original', 'original-before')
assert rc == 0 and prepared['state'] == 'NM_HANDBACK_RELEASE_PREPARED' and prepared['reviewSha256'] == digest
intent = WRITER / 'nm-ownership' / f'{parent}.handback-release-intent.json'
rc, _ = call('handback-release-apply', 'wrong-digest', '0' * 64)
assert rc == 1 and kernel() == before and not intent.exists()
rc, done = call('handback-release-apply', 'apply', digest)
if rc != 0:
    call('handback-release-original', 'failed-original')
    raise SystemExit(rc)
assert done['state'] == 'NM_HANDBACK_RELEASED' and done['operationId'] == parent
assert done['kernelGeneration'] == 84 and not done['agentOwnerGrant'] and not done['unitActionsIssued']
after = kernel()
assert after == [row for row in before if not automatic_nat(row)]
print('Exact outside-table declarations, ordered rule handles and parameters preserved', len(after))
rc, original = call('handback-release-original', 'original-after')
assert rc == 0 and original == done
rc, resumed = call('handback-release-apply', 'same-id-no-redispatch', digest)
assert rc == 0 and resumed == done and kernel() == after
show_slots(prepared['review'])
for suffix in ('plan', 'intent', 'nat-issued', 'receipt'):
    record = WRITER / 'nm-ownership' / f'{parent}.handback-release-{suffix}.json'
    print('Record', suffix, record.stat().st_ino, hashlib.sha256(record.read_bytes()).hexdigest())
print('Released original', parent, matrix, restore, done['kernelSha256'], done['kernelGeneration'])
