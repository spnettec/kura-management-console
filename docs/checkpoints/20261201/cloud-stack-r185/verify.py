"""Validate the committed R185 receipts without starting the retained fixture."""
import collections
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


def requests(receipt, method):
    return [entry for entry in receipt['requests'] if entry['method'] == method]


saved = read('cloud-readback-failure')
assert saved['pass'] and saved['blockedReadbacks'] == 5
assert [r['outcome'] for r in requests(saved, 'updateStackComponentConfiguration')] == ['OK']
stale = read('ssl-conflict')
assert [(r['outcome'], r['conflict']) for r in requests(stale, 'updateConfiguration')] == [('OK', False), ('EX', True)]
assert [r['outcome'] for r in requests(read('ssl-recover-zh'), 'updateConfiguration')] == ['OK']

assert read('cloud-cold-zh')['readback'] == read('cloud-read-zh')['readback'] == {
    'retry': 62, 'keepAlive': 31, 'broker': 'mqtt://127.0.0.1:28185/', 'members': 3}
assert read('ssl-cold-zh')['revocationMode'] == 'CRL_ONLY'
assert read('transport-dirty')['reproduced'] and read('transport-dirty')['writes'] == 0
assert not read('transport-dirty')['applyEnabled']
assert [r['outcome'] for r in requests(read('connect-rpc'), 'connectDataService')] == ['OK']
assert (HERE / 'mqtt-client.log').read_text().count('CONNACK to r185-raw-fixture (0, 0)') == 1

history = read('snapshot-history')
assert len({(r['rootPid'], r['dataPid'], r['transportPid']) for r in history}) == 1
assert history[0]['ssl'] is None
assert all(r['ssl']['ssl.revocation.check.enabled']['value'] == 'false' for r in history[1:])
assert [(r['data']['connect.retry-interval']['value'], r['transport']['keep-alive']['value'],
         r['ssl']['ssl.revocation.mode']['value'] if r['ssl'] else None) for r in history] == [
    ('60', '30', None), ('60', '30', 'PREFER_OCSP'), ('61', '30', 'PREFER_OCSP'),
    ('62', '30', 'PREFER_OCSP'), ('62', '30', 'PREFER_CRL'), ('62', '30', 'CRL_ONLY'),
    ('62', '31', 'CRL_ONLY')]

trace = [json.loads(line)['action'] for line in (HERE / 'browser-dispatch.jsonl').read_text().splitlines()]
assert collections.Counter(trace) == collections.Counter({
    'create-r185-raw': 1, 'create-r185-ssl': 1, 'save-retry-61': 1, 'save-retry-62-once': 1,
    'save-ssl-crl': 1, 'stale-ssl-rejected': 1, 'save-ssl-reloaded': 1, 'save-transport': 1,
    'connect-r185-fixture': 1})
print('R185 receipts verified')
