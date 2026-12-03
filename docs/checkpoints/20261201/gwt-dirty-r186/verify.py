"""Validate the committed R186 receipts without starting the retained fixture."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


aggregate = read('aggregate')
initial = read('inspect')
cold = read('cold-zh')
ssl = read('ssl-revert-zh')
assert all(r['pass'] for r in (aggregate, initial, cold, ssl))
assert [test['applyEnabled'] for test in aggregate['proofs']] == [
    False, True, False, True, True, True, False, True, True, False, True, False]
assert aggregate['actions'] == ['single-confirm-keep-alive-37']
writes = [r for r in aggregate['requests'] if r['method'].startswith('update')]
assert [(r['method'], r['status'], r['outcome']) for r in writes] == [
    ('updateStackComponentConfiguration', 200, 'OK')]
assert all(not r['actions'] for r in (initial, cold, ssl))
assert aggregate['readback'] == cold['readback']
assert cold['readback'] == dict(initial['readback'], keepAlive=37)
assert ssl['readback'] == {'revocationMode': 'CRL_ONLY', 'reverted': True}

before = read('history-entry')
after = read('history-after-restart')
assert len(before) == 7 and len(after) == 8 and before == after[:-1]
previous, current = before[-1], after[-1]
assert current['transport']['keep-alive'] == {'type': 'Integer', 'value': '37'}
assert previous['transport']['keep-alive'] == {'type': 'Integer', 'value': '31'}
assert all(current[key] == previous[key] for key in ('rootPid', 'dataPid', 'transportPid', 'data', 'ssl'))
assert all(current['transport'][key] == previous['transport'][key] for key in ('broker-url', 'client-id'))

codes = dict(line.split() for line in (HERE / 'exit-codes.tsv').read_text().splitlines())
for stage in ('gwt-reactor', 'resume-persistent-root', 'package-upgrade', 'package-payload-and-continuity',
              'browser-aggregate', 'same-root-main-restart', 'browser-cold-zh', 'browser-ssl-revert-zh',
              'park', 'cleanup'):
    assert codes[stage] == '0', stage
print('R186 receipts verified')
