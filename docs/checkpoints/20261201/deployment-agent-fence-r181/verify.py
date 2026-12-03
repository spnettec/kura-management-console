from pathlib import Path
import json

root = Path(__file__).resolve().parent
def read(name):
    return (root / name).read_text()

def event(name, prefix):
    return next(line.removeprefix(prefix) for line in read(name).splitlines() if line.startswith(prefix))

codes = dict(row.split('\t') for row in read('exit-codes.tsv').splitlines())
assert {key: code for key, code in codes.items() if code != '0'} == {'package-precreated-destination': '1'}
for stage in ('baseline', 'interrupt', 'cold-restart', 'cold', 'cold-socket', 'finish', 'final-socket', 'installed-payload', 'park'):
    assert codes[stage] == '0'
assert 'Ran 99 tests' in read('agent-contracts-summary.txt')
assert '30d02f5' in read('agent-revision') and 'Version: 0.1.0~r181.30d02f5-1' in read('package.log')
assert 'Direct purge with locked registry exit=1' in read('interrupt.log')
for phase in ('interrupt', 'cold', 'finish'):
    assert 'Core start while guarded exit=1' in read(phase + '.log')
assert 'NRestarts=0' in read('cold.log') and 'ActiveState=active' in read('cold.log')
assert event('cold.log', 'Previous D-Bus ') != event('cold.log', 'Current D-Bus ')
assert event('baseline.log', 'InvocationID=') != event('cold.log', 'InvocationID=')
assert event('cold.log', 'InvocationID=') == event('finish.log', 'InvocationID=')
for phase, available in (('cold', False), ('final', True)):
    status = json.loads(read(phase + '-socket.json'))
    assert status['agentAvailable'] is True and status['kuraAvailable'] is available
original = [json.loads(line) for line in read('baseline.log').splitlines() if line.startswith('{')]
cold = [json.loads(line) for line in read('cold.log').splitlines() if line.startswith('{')]
assert original == cold and len(cold) == 1 and cold[0]['currentReadiness'] == 'READY'
assert sum(line.startswith('PAYLOAD\t') for line in read('installed-payload.log').splitlines()) == 273
assert read('park.log').rstrip().endswith('exited 0')
print('Original Main fence, cold Agent presence, socket states and restored packages verified')
