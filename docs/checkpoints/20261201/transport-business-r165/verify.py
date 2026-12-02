"""Recheck the published transport operation against the original task and identity receipts."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


registered = read('registration')
assert registered['registerStatus'] == 201 and registered['readStatus'] == 200
assert registered['onlineBeforeBind'] is False
identity = registered['receipt']
assert identity['bindingGeneration'] == 1
stage = read('staged-manifest')
enrollment = read('enrollment')
assert stage['requestId'] == enrollment['requestId']
assert enrollment['gateway'] == stage['gatewayId'] == identity['id']
assert enrollment['certificateSha256'] == stage['clientCertificateSha256'] == identity['certificateSha256']
for name, online in (('bound-center', True), ('before-maintenance-center', False),
                     ('migrated-center', True), ('final-off-center', False)):
    observed = read(name)
    assert observed['online'] is online
    if online:
        assert observed['kuraAvailable'] is True
    assert all(observed[key] == value for key, value in identity.items())

current = read('transport-current')
status = read('transport-status')
result = read('transport-result')
config = result['config']
assert result['schemaVersion'] == 2 and config['schemaVersion'] == 1
assert current['requestId'] == status['requestId'] == result['requestId'] == config['requestId']
assert current['state'] == 'CONFIGURED'
assert status['state'] == 'APPLIED' and status['currentReadiness'] == 'READY'
assert status['unitStarted'] is False and status['remoteEnabled'] is False and status['replayed'] is False
assert config['originalEndpoint'] == current['originalEndpoint'] == stage['endpoint'] == 'https://127.0.0.1:18444'
assert config['endpoint'] == current['endpoint'] == 'https://127.0.0.1:28444'
assert config['gatewayId'] == identity['id']
assert read('browser-running')['applyDisabled']
assert all(item in read('browser')['readback'] for item in (current['requestId'], config['endpoint'], config['originalEndpoint']))
connection = (HERE / 'migrated-sockets.txt').read_text().splitlines()
assert ':28444 uid:' in connection[1] and '/kura-management-agent-v2.service' in connection[1]
assert all('/kura-management-agent-v2.service' not in row for row in connection[2:])

parsed = [json.loads(row) for row in (HERE / 'gui-tasks.jsonl').read_text().splitlines()]
gui = {(row['id'], row['state'], str(row['operation']), '1') for row in parsed if 'state' in row}
db = {tuple(row.split('|')) for row in (HERE / 'tasks-after.txt').read_text().splitlines()}
assert len(gui) == 3 and gui == db and all(row[1] == 'SUCCEEDED' for row in db)
inspected = result['retainedBusiness']
assert inspected['nativeUid'] > 0 and inspected['noNewPrivileges'] is True
before = inspected['inventory']
after = read('post-history')
assert before == after['inventory'] and before['executionStates'] == {'SUCCEEDED': 3}
assert before['unresolvedExecutions'] == 0 and before['recordsChanged'] is False and before['replayPerformed'] is False
assert config['identityReceiptSha256'] == after['summary']['identityReceiptSha256']
assert (HERE / 'payload-preserved.txt').read_text().count(': OK') == 6
print('R165 identity, transport operation, three executions and post-migration history verified')
