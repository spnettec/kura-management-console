import ast
from hashlib import sha256
import json
from pathlib import Path

root = Path(__file__).parent


def read(name):
    return (root / name).read_text()


def load(name):
    return json.loads(read(name))


deployed = load('ui-deploy.json')
frozen = load('ui-freeze.json')
operation = frozen['maintenanceOperationId']
deployment = frozen['deploymentId']
assert deployed['deploymentId'] == deployment and deployed['pass']
record = load('unknown-while-process-stopped.json')
assert record['operationId'] == operation and record['deploymentId'] == deployment
assert record['phase'] == 'UNKNOWN' and record.get('stopReceipt') is None
assert record.get('newGeneration') is None and record.get('completionReceipt') is None
assert set(record['stageClaims']) == set(record['stageIntents']) == {'freeze','stop'}
assert set(record['intents']) == set(record['receipts']) == {'disable-restart','freeze','stop'}
assert record['intents']['stop']['action'] == 'pidfd SIGINT'
assert record['receipts']['stop']['signalDelivered'] and record['receipts']['stop']['signal'] == 'SIGINT'
for name in ['unknown-after-process-exited.json','unknown-after-fresh-browser.json','unknown-before-park.json','unknown-after-park.json']:
    assert read(name) == read('unknown-while-process-stopped.json')
stop = load('scheduler-stopped.json')
resume = load('scheduler-resumed.json')
assert stop['fixtureSignal'] == 'SIGSTOP' and resume['fixtureSignal'] == 'SIGCONT'
assert stop['operationId'] == resume['operationId'] == operation
assert stop['process'] == resume['process'] == record['receipts']['stop']['process']
assert resume['process']['uid'] == 999 and resume['process']['pid'] == resume['process']['containerInitPid']
assert stop['kernelStateBeforeContinueOrAfterStop'].startswith('T')
assert resume['kernelStateBeforeContinueOrAfterStop'].startswith('T')
assert (int(resume['pending'], 16) | int(resume['sharedPending'], 16)) & 2
image = load('formal-image.json')['image']
assert resume['process']['exeSha256'] == image['binarySha256']
assert record['oldGeneration']['image']['imageId'] == image['imageId']
assert record['oldGeneration']['image']['sourceRevision'] == image['sourceRevision']
center = record['oldGeneration']['containerId']
assert stop['containerId'] == resume['containerId'] == center
assert read('original-exited.tsv').split() == [center,'exited','0','0','false','no']

for name in ('ui-stop-timeout.json','ui-observe-after-exit.json'):
    observed = load(name)
    assert observed['pass'] and observed['maintenanceOperationId'] == operation and observed['deploymentId'] == deployment
    assert set(observed['disabled']) == {'dockerFreeze','dockerStop','dockerResume','dockerUpgrade','dockerVerifyStarted'}
assert load('ui-stop-timeout.json')['savedStep'] == 'STOP_REQUESTED'
assert load('ui-observe-after-exit.json')['savedStep'] == 'BEGIN_REQUESTED'
assert load('fence-before.json') == load('fence-after.json')
assert load('fence-after-park.json') == load('fence-before.json')['active']
assert load('fence-after-park.json')['operationId'] == operation
assert load('fence-after-park.json')['phase'] == 'FROZEN'

before = read('capture-before.txt').splitlines()
after = read('stopped-state-and-db.txt').splitlines()
assert [row for row in before if row.startswith(('state ','db '))] == [
    row for row in after if row.startswith(('state ','db '))
]
assert ast.literal_eval(next(row.removeprefix('process ') for row in before if row.startswith('process '))) == resume['process']
server_pem_sha = sha256((root/'server-public.pem').read_bytes()).hexdigest()
assert any(line.startswith('state '+server_pem_sha+' ') and line.endswith('/server.pem') for line in before)
installer = load('formal-installer.json')
assert installer['sha256'] == read('installer.sha256').split()[0]
assert 'Ran 27 tests' in read('arm64-packaging-tests.log') and read('arm64-packaging-tests.log').rstrip().endswith('OK')
assert 'NRestarts=0' in read('original-stop-worker-unit.txt')
assert read('protected-before.txt') == read('protected-after.txt')
assert read('root-before-poweroff.txt').strip() in read('scene.log').splitlines()
nested = read('nested-parked.tsv').splitlines()
assert len(nested) == 2
assert all(row.split()[1:] == ['exited','0','0','false'] for row in nested)
outer = read('outer-parked.tsv').split()
assert outer[0] == read('id').strip() and outer[1:] == ['exited','130','0','false']
assert 'Powering off.' in read('systemd-poweroff.txt')
for kind in ('docker','orb','parallels'):
    assert sorted(read('before-' + kind).splitlines()) == sorted(read('after-' + kind).splitlines())
cleanup = load('cleanup.json')
assert cleanup['sha256'] == read('engine-archive.sha256').split()[0]
assert cleanup['bytes'] == 187896320 and cleanup['workspaceDirectoryReductionKiB'] == 0
codes = dict(line.split('\t') for line in read('exit-codes.tsv').splitlines())
assert codes['ui-stop-timeout'] == codes['ui-observe-after-exit'] == '0'
assert codes['parked-root-cold-read-original-unknown-and-fence'] == '0'
print('R203 original stop uncertainty, GUI guards, frozen fence, data and parked scene checks passed')
