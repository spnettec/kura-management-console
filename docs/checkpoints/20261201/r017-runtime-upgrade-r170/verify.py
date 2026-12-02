from pathlib import Path
import hashlib
import json
import re

root = Path(__file__).resolve().parent


def read(name):
    return (root/name).read_text()


def record(stage):
    return json.loads(next(line for line in read(stage + '.txt').splitlines() if line.startswith('{"schemaVersion"')))


def invariant(stage):
    return [line for line in read(stage + '.txt').splitlines()
            if line.startswith(('Root ', 'Runtime activation link ', 'Remote switch OFF', 'EXECUTION STORE LOGICAL SHA256'))
            or re.match(r'^[0-9a-f]{64}  /', line)]


def main(stage):
    return next(row for row in record(stage)['services'] if row['unit'] == 'kura.service')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


stopped = json.loads(read('browser-stopped.json'))
activated = json.loads(read('browser-activated.json'))
identity, operation = map(json.loads, read('original-activated.log').splitlines())
identifier = stopped['operationId']
assert stopped['ordinaryDenied'] and identifier == activated['operationId'] == identity['operationId'] == operation['operationId']
assert identity['state'] == 'ACTIVATED' and identity['currentStopped'] is False
assert operation['stopReceipt']['intentSha256'] == digest(operation['stopIntent'])
assert operation['activationIntent']['stopReceiptSha256'] == digest(operation['stopReceipt'])
assert operation['activationReceipt']['intentSha256'] == digest(operation['activationIntent'])
assert operation['stopIntent']['scope']['bootId'] == operation['activationIntent']['bootId']
assert operation['stopIntent']['scope']['root'] == [229, 11963672]
assert len(invariant('before')) == 12
for phase in ('unchecked', 'stopped', 'configured', 'activated'):
    assert invariant(phase) == invariant('before')
    assert 'UnitFileState=enabled-runtime' in read(phase + '.txt')
assert main('before')['pid'] == main('unchecked')['pid'] == 3048
assert main('stopped')['pid'] == main('configured')['pid'] == 0
assert main('activated')['pid'] == 10499
assert 'Java Main 10499 lease /run/kura-key-service/writers/lease.lock' in read('main-after.log')
assert 'Recovery HTTPS 200' in read('main-after.log')
for phase in ('unpack', 'configure'):
    assert identifier + '.json: OK' in read(phase + '.log')
assert read('installed-payload.tsv').count('PAYLOAD\t') == 273
assert 'kura-core-osgi-api2' in read('unpack.log')
assert 'exited 0 []' in read('park.log')
assert 'verified_duplicate_debs\t120' in read('cleanup.tsv')
codes = dict(line.split('\t') for line in read('exit-codes.tsv').splitlines())
assert codes.pop('installer-doc-observation') == '1'
assert all(code == '0' for code in codes.values())
print('R170 real Cockpit maintenance, runtime unit selection, successor and retained state verified')
