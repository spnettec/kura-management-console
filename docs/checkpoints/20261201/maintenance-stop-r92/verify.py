"""Verify installed gateway receipts and the service observations alongside them."""
import hashlib
import json
from pathlib import Path

base = Path(__file__).parent


def snapshot(name):
    lines = (base / (name + '.txt')).read_text().splitlines()
    records = [json.loads(line) for line in lines if line.startswith('{')]
    journals = {item['operationId']: item for item in records if 'stopIntent' in item}
    overview = next(item for item in records if 'services' in item)
    services = {row['unit']: row for row in overview['services']}
    hashes = [line for line in lines if line.endswith((' results.sqlite', ' remote-management.json'))]
    boot_policy = [line for line in lines if line.startswith('UnitFileState=')]
    return journals, overview, services, hashes, boot_policy


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(raw).hexdigest()


def state(name):
    return json.loads((base / name).read_text())


def assert_inactive(services):
    assert all(row['state'] == 'inactive' and row['pid'] in (0, None)
               and row['connections'] in (0, None) and not row['jobPending'] for row in services.values())


before, unchecked, stopped, granted, activated, unknown = [
    snapshot(name) for name in ('before', 'unchecked', 'stopped', 'granted', 'activated', 'unknown')]
assert not before[0] and not unchecked[0]
assert before[2] == unchecked[2]
assert all(before[3:] == item[3:] for item in (unchecked, stopped, granted, activated, unknown))
browser = state('browser.json')
operation = browser['operationId']
stop_record, grant_record, activation_record = (item[0][operation] for item in (stopped, granted, activated))
assert stop_record['stopReceipt'] == {'intentSha256': digest(stop_record['stopIntent']), 'returnCode': 0}
assert all(item['stopIntent'] == stop_record['stopIntent']
           and item['stopReceipt'] == stop_record['stopReceipt'] for item in (grant_record, activation_record))
assert grant_record['authorizationId'] == granted[1]['requestId'] == activated[1]['requestId']
assert granted[1]['permission'] == activated[1]['permission'] == 'GRANTED'
assert activated[1]['readiness'] == 'READY'
assert_inactive(stopped[2])
assert_inactive(granted[2])
assert 'activationIntent' not in grant_record
assert activation_record['activationIntent']['stopReceiptSha256'] == digest(stop_record['stopReceipt'])
assert activation_record['activationReceipt'] == {
    'intentSha256': digest(activation_record['activationIntent']), 'returnCode': 0}
for unit in activation_record['activationIntent']['units']:
    assert activated[2][unit]['state'] == 'active'
assert '/run/kura-key-service/writers/lease.lock' in (base / 'activated.txt').read_text()
lost = state('unknown.json')
assert lost['operationId'] != operation and lost['state'] == 'UNKNOWN' and lost['currentStopped']
assert_inactive(unknown[2])
assert unknown[0][operation] == activation_record
assert set(unknown[0][lost['operationId']]) == {'schemaVersion', 'operationId', 'stopIntent'}
uncertain_page = state('browser-unknown.json')
assert uncertain_page['operationId'] == lost['operationId']
assert all(uncertain_page[key] is True for key in (
    'serviceActivationDisabled', 'authorizationDisabled', 'newStopDisabled'))
print('R92 original maintenance, separate activation, data continuity and UNKNOWN fence verified')
