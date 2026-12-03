"""Verify R188's package, original operation and database receipts offline."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / (name + '.json')).read_text())


def lines(name):
    return (ROOT / name).read_text().splitlines()


def image(variant):
    return read(variant + '-image')['image']


steps = ('deploy', 'credential', 'maintain', 'stop-original', 'resume-original')
assert all(read('ui-' + step)['pass'] for step in steps)
deploy, upgrade, resume = (read('ui-' + phase) for phase in ('deploy', 'maintain', 'resume-original'))
assert deploy['deploymentId'] == upgrade['deploymentId'] == resume['deploymentId']
assert resume['maintenanceOperationId'] == read('ui-stop-original')['maintenanceOperationId']
older, current, installed, upgraded, resumed = map(json.loads, lines('operation-receipts.jsonl'))
assert [r['phase'] for r in (older, current, installed, upgraded, resumed)] == ['APPLIED'] * 3 + ['COMPLETE'] * 2
for record, variant in ((older, 'older'), (current, 'current')):
    assert record['operationId'] == deploy[variant + 'ImportOperationId']
    assert record['image'] == image(variant)
    assert record['intents']['load']['issued'] and record['receipts']['load']['commandReturnedSuccess']
assert installed['operationId'] == deploy['deploymentId']
assert installed['image'] == older['image']
assert installed['containerId'] == upgraded['oldGeneration']['containerId']
assert upgraded['newGeneration'] == resumed['oldGeneration']

for record, report, stage in ((upgraded, upgrade, 'upgrade'), (resumed, resume, 'resume')):
    op = record['operationId']
    assert op == report['maintenanceOperationId']
    assert set(record['stageIntents']) == set(record['stageClaims']) == {'freeze', 'stop', stage}
    assert record['stopReceipt']['signal'] == 'SIGINT' and record['stopReceipt']['exitCode'] == 0
    assert record['stopReceipt']['forcedSignalIssued'] is False
    assert record['newGeneration']['command'] == ['serve-maintenance', op]
    assert record['newGeneration']['image'] == image('current')
    assert record['newGeneration']['volume'] == installed['volume']
    assert record['fencedStartupVerified']['databaseReadiness']
    assert record['fencedStartupVerified']['originalFenceStillPresent']
    assert record['fencedStartupVerified']['containerId'] == record['newGeneration']['containerId']
    assert record['completionReceipt']['operationId'] == op and record['completionReceipt']['state'] == 'APPLIED'
    assert set(record['intents']) == set(record['receipts'])

first, second, third = (lines(f'capture-{phase}.txt') for phase in ('before', 'after', 'after-resume'))
assert first[2:] == second[2:] == third[2:]
assert len({first[0], second[0], third[0]}) == 3
assert first[0].endswith(image('older')['imageId'])
assert second[0].endswith(image('current')['imageId']) and third[0].endswith(image('current')['imageId'])
assert 'original administrator login HTTP 200' in third
assert 'HTTPS READY 1' in third
codes = dict(line.split() for line in lines('exit-codes.tsv'))
for step in ('build-installer', 'cockpit-install', 'pair-operations', 'arm64-packaging-tests-final',
             'capture-before', 'capture-after', 'capture-after-resume', 'park-fixture-verified'):
    assert codes[step] == '0', step
park = lines('nested-park.txt')
assert len(park) == 5 and all(line.endswith('exited 0') for line in park[:4])
assert park[-1].endswith('exited 130 0 false')
print('R188 receipts verified')
