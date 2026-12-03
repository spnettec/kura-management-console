from pathlib import Path
import json

root = Path(__file__).resolve().parent
def read(name):
    return (root / name).read_text()

codes = dict(row.split('\t') for row in read('exit-codes.tsv').splitlines())
assert {key: code for key, code in codes.items() if code != '0'} == {
    'cold-agent-is-active': '3', 'cleanup-stop-transient-unit': '5'}
assert 'ACTIVE-PURGE 1' in read('active-refusal.log')
interrupted = read('interrupt.log')
assert 'DIRECT-PURGE-WITH-LOCK 1' in interrupted and 'purge ok half-installed' in interrupted
gate, = (json.loads(row) for row in interrupted.splitlines() if row.startswith('{'))
assert gate['schema'] == 3 and gate['action'] == 'remove' and gate['root'].startswith('240:12169689:')
for phase in ('interrupt', 'cold-inspect', 'unpack'):
    assert 'MAIN-BLOCKED 1' in read(phase + '.log')
cold = read('cold-inspect.log').splitlines()
ids = [json.loads(row.split('D-Bus ', 1)[1])['data'][0] for row in cold if 'D-Bus {' in row]
assert len(ids) == 2 and ids[0] != ids[1]
assert 'Unreviewed effective Core unit' in read('cold-agent-errors.log')
assert 'DIRECT-PURGE-RESUME 0' in read('finish-purge.log')
assert 'Recovery HTTPS 200; Deployment package payload absent' in read('main-absent.log')
assert 'ALREADY_APPLIED' in read('final-business.log')
assert read('dispatched.manifest') == read('final.manifest')
assert len(read('final.manifest').splitlines()) == 30
assert sum(line.startswith('PAYLOAD\t') for line in read('installed-payload.log').splitlines()) == 273
assert read('final-park.log').rstrip().endswith('exited 0')
print('Original Deployment transition, retained FileMove records, and cold Agent refusal verified')
