"""Apply the one approved R292 release plan through the original takeover operation (R232 sequence)."""
import grp
import hashlib
import json
from pathlib import Path
import subprocess

BASE = Path('/srv/yofc-r297')
WRITER = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == BASE / 'release'
assert (BASE / 'root').read_text().strip() == subprocess.check_output(['stat', '-c', '%d:%i', '/'], text=True).strip()
assert (BASE / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
parent = (BASE / 'operation.id').read_text().strip()
matrix = (BASE / 'matrix-operation.id').read_text().strip()
restore = (BASE / 'restore.id').read_text().strip()
approval = json.loads((BASE / 'prepare.raw').read_bytes())['result']['confirmationToken']
wire = json.dumps({'confirmationToken': approval}).encode()
actor = ['/usr/bin/yofc-management-agent', 'native-nm-startup', parent]
plan = WRITER / 'nm-ownership' / f'{parent}.handback-release-plan.json'
prepared = json.loads(Path('release-prepare.raw').read_bytes())
digest = prepared['reviewSha256']
assert prepared['state'] == 'NM_HANDBACK_RELEASE_PREPARED'
print('Release plan', plan.stat().st_ino, hashlib.sha256(plan.read_bytes()).hexdigest(), 'review', digest, flush=True)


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


before = kernel()
assert sum(automatic_nat(row) for row in before) == 3
rc, original = call('handback-release-original', 'original-before')
assert rc == 0 and original['state'] == 'NM_HANDBACK_RELEASE_PREPARED' and original['reviewSha256'] == digest
intent = WRITER / 'nm-ownership' / f'{parent}.handback-release-intent.json'
rc, _ = call('handback-release-apply', 'wrong-digest', '0' * 64)
assert rc == 1 and kernel() == before and not intent.exists()
rc, done = call('handback-release-apply', 'apply', digest)
if rc != 0:
    call('handback-release-original', 'failed-original')
    raise SystemExit(rc)
assert done['state'] == 'NM_HANDBACK_RELEASED' and done['operationId'] == parent
assert not done['agentOwnerGrant'] and not done['unitActionsIssued']
after = kernel()
assert after == [row for row in before if not automatic_nat(row)]
print('Exact outside-table declarations, ordered rule handles and parameters preserved', len(after))
rc, original = call('handback-release-original', 'original-after')
assert rc == 0 and original == done
rc, resumed = call('handback-release-apply', 'same-id-no-redispatch', digest)
assert rc == 0 and resumed == done and kernel() == after
for suffix in ('plan', 'intent', 'nat-issued', 'receipt'):
    record = WRITER / 'nm-ownership' / f'{parent}.handback-release-{suffix}.json'
    print('Record', suffix, record.stat().st_ino, hashlib.sha256(record.read_bytes()).hexdigest())
assert subprocess.check_output(['systemctl', 'show', '-P', 'MainPID', 'kura.service'], text=True).strip() == '0'
print('Released original', parent, matrix, restore, done['kernelSha256'], done['kernelGeneration'])
