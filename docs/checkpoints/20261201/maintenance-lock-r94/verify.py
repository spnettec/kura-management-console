"""Correlate the installed stop, interleaving and activation records."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).parent


def read(name):
    return json.loads((root / (name + '.json')).read_text())


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(raw).hexdigest()


clean, writer, stop, stopped, activated, journal = [read(name) for name in (
    'clean', 'writer-first', 'stop-first', 'stopped', 'activated', 'final-journal')]
operation = stopped['operationId']
assert clean['canStop'] and clean['active'] is None and not clean['review']['remoteEnabled']
assert writer['operationId'] == stop['operationId'] == activated['operation']['operationId'] == journal['operationId'] == operation
assert not writer['canStop'] and writer['stopExit'] == 1 and not writer['intentPresent'] and writer['sameServices']
assert stop['nativeWriterExit'] == [9, 9] and stop['nativeReaderExit'] == [0, 0]
assert stop['systemdStopReturnedSuccess']
intent = journal['stopIntent']
assert intent['systemChangeLock'] == stop['lock'] and intent['scope']['initializationId'] == stopped['initializationId']
assert intent['reviewSha256'] == clean['reviewSha256']
assert journal['stopReceipt'] == {'intentSha256': digest(intent), 'returnCode': 0}
assert stopped['state'] == 'STOPPED' and stopped['currentStopped']
activation = journal['activationIntent']
assert activation['units'] == intent['units'] and activation['stopReceiptSha256'] == digest(journal['stopReceipt'])
assert journal['activationReceipt'] == {'intentSha256': digest(activation), 'returnCode': 0}
assert activated['operation']['state'] == 'ACTIVATED' and activated['overview']['readiness'] == 'READY'
services = {row['unit']: row for row in activated['overview']['services']}
assert all(services[unit]['state'] == 'active' for unit in activation['units'])
assert '/run/kura-key-service/writers/lease.lock' in (root / 'pre-park.txt').read_text()
print('R94 original writer exclusion, same-ID stop and separate activation verified')
