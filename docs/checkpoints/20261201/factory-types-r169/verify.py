from pathlib import Path
import re

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


request = read('request').strip()
rejected = read('rejected-request').strip()
pid = read('pid').strip()
assert request != rejected
for phase, submitted in [('create', 'true'), ('cold', 'false')]:
    log = read(f'live-{phase}-typed.log')
    assert f'phase={phase} request={request} pid={pid}' in log
    assert f'negative request={rejected} pid={pid}-invalid receipt=REJECTED reason=INVALID_ARGUMENT' in log
    assert 'cm=absent service=absent snapshots=unchanged' in log and f'submitted={submitted}' in log
    assert 'receipt=CORE_COMMITTED' in log
    assert read(f'{phase}.subscriber').strip() == f'r169/factory/{phase} {request}:{phase}'
    broker = read('broker-delivery.log')
    assert broker.count(f'Received PUBACK from r169-observer-{phase}-{pid}') == 1
assert f'rejected root operation {rejected} dispatch-intent=absent' in read('journal-readonly.log')
assert sum(line.endswith(rejected[3:] + '.rejected') for line in read('journal-readonly.log').splitlines()) == 1
before, after = read('main-before.log'), read('main-after.log')
pattern = r'^(Root .*|.*machine-id|.*snapshot_.*)$'
assert re.findall(pattern, before, re.M) == re.findall(pattern, after, re.M)
assert re.search(r'^InvocationID=(.*)$', before, re.M)[1] != re.search(r'^InvocationID=(.*)$', after, re.M)[1]
assert all('NoNewPrivs:\t1' in log and 'writers/lease.lock' in log and 'Recovery HTTPS 200' in log for log in (before, after))
assert read('installed-payload.tsv').count('PAYLOAD\t') == 273
jar_pairs = [row.split('\t')[2] for row in read('configuration-jar-pair.tsv').splitlines()]
assert len(jar_pairs) == 2 and len(set(jar_pairs)) == 1
assert read('core-deb.sha256').split()[0] in read('stage.log')
assert 'kura-core-osgi-api2' in read('debian-controls.txt')
assert 'Tests run: 311, Failures: 0, Errors: 0, Skipped: 0' in read('build-results.txt')
assert 'Tests run: 2, Failures: 2, Errors: 0, Skipped: 0' in read('build-results.txt')
assert read('park.log').count('exited 0 []') == 2
codes = dict(line.split('\t') for line in read('exit-codes.tsv').splitlines())
assert codes.pop('finish-wrapper') == '127'
assert all(code == '0' for code in codes.values())
print('R169 durable rejection, paired formal payload, broker delivery and original receipts verified')
