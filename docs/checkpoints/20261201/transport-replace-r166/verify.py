"""Verify the archived port publications and continuity of the original gateway and tasks."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


registered = read('registration')
assert registered['registerStatus'] == 201 and registered['readStatus'] == 200
assert registered['onlineBeforeBind'] is False
identity = registered['receipt']
assert identity['bindingGeneration'] == 1
enrollment = read('enrollment')
stage = read('staged-manifest')
assert enrollment['requestId'] == stage['requestId']
assert enrollment['gateway'] == stage['gatewayId'] == identity['id']
assert enrollment['certificateSha256'] == stage['clientCertificateSha256'] == identity['certificateSha256']
for phase in ('bound', 'first-on', 'second-on', 'final-off'):
    observed = read(phase + '-center')
    assert all(observed[k] == value for k, value in identity.items())
    assert observed['online'] is (phase != 'final-off')
    if observed['online']:
        assert observed['kuraAvailable'] is True

first, second = (read(phase + '-result') for phase in ('first', 'second'))
assert first['schemaVersion'] == 2 and second['schemaVersion'] == 3
assert first['requestId'] != second['requestId']
assert second['previousPublication'] == {
    'schemaVersion': 1,
    'requestId': first['requestId'],
    'sha256': hashlib.sha256((HERE / 'first-result.json').read_bytes()).hexdigest(),
}
assert first['retainedBusiness']['inventory'] == second['retainedBusiness']['inventory']
assert first['retainedBusiness']['inventory']['executionStates'] == {'SUCCEEDED': 3}
assert first['config']['identityReceiptSha256'] == second['config']['identityReceiptSha256']
assert first['retainedBusiness']['nativeUid'] == second['retainedBusiness']['nativeUid'] > 0
for phase, port, record, view in (('first', 28444, first, 'browser'), ('second', 18444, second, 'browser-return')):
    result = read(phase + '-status')
    current = read(phase + '-transport')
    endpoint = f'https://127.0.0.1:{port}'
    assert result['state'] == 'APPLIED' and result['currentReadiness'] == 'READY'
    assert result['unitStarted'] is False and result['remoteEnabled'] is False and result['replayed'] is False
    assert current['requestId'] == record['requestId'] == result['requestId']
    assert current['originalEndpoint'] == record['config']['originalEndpoint'] == 'https://127.0.0.1:18444'
    assert current['endpoint'] == record['config']['endpoint'] == endpoint
    expected = f'Selected connection address {endpoint}'
    assert expected in read(view)['readback'] and result['requestId'] in read(view)['readback']
    lines = (HERE / f'{phase}-socket.txt').read_text()
    assert f':{port} uid:' in lines and 'cgroup:/system.slice/kura-management-agent-v2.service' in lines
    preserved = (HERE / f'{phase}-preserved.txt').read_text()
    for name in ('enrollment/identity.json', 'results.sqlite', 'results.sqlite.plan-key', 'remote-management.json'):
        assert name + ': OK' in preserved

previous = read('previous-status')
assert previous['requestId'] == first['requestId'] and previous['state'] == 'APPLIED'
assert previous['currentReadiness'] == 'REFUSED' and previous['replayed'] is False
assert (HERE / 'first-receipt-preserved.txt').read_text().splitlines() == [
    'intent.json: OK', 'result.json: OK', 'published.json: OK',
]
assert (HERE / 'tasks-before.txt').read_bytes() == (HERE / 'tasks-after.txt').read_bytes()
db = {tuple(line.split('|')) for line in (HERE / 'tasks-after.txt').read_text().splitlines()}
assert len(db) == 3 and all(row[1] == 'SUCCEEDED' for row in db)
print('R166 both port publications, retained first receipts and three PostgreSQL tasks verified')
