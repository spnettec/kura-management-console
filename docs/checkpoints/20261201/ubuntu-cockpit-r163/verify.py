"""Check retained R163 receipts and cross-check public X.509 material."""
import hashlib
import json
from pathlib import Path
import ssl
import subprocess

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads((ROOT / path).read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def public_sha(kind, path):
    pem = subprocess.check_output(['openssl', kind, '-in', path, '-pubkey', '-noout'])
    der = subprocess.check_output(['openssl', 'pkey', '-pubin', '-outform', 'DER'], input=pem)
    return hashlib.sha256(der).hexdigest()


initial = read('initial/final-observed.json')
initial_record = read('initial/final-maintenance.json')
assert initial['state'] == 'UNKNOWN' and not initial['currentStopped']
assert initial['operationId'] == initial_record['operationId']
assert initial_record['activationIntent']['importOperationId'] == initial['importOperationId']
assert 'activationReceipt' not in initial_record

stopped, imported, active = (read(f'verified/{step}.json') for step in ('stopped', 'imported', 'activated'))
record = read('verified/final-maintenance.json')
final = read('verified/final-observed.json')
for receipt, state, inactive in ((stopped, 'STOPPED', True),
                                 (imported, 'IMPORTED', True),
                                 (active, 'ACTIVATED', False)):
    assert receipt['operationId'] == record['operationId'] != initial['operationId']
    assert receipt['bundle'] == record['intent']['bundle']
    assert receipt['state'] == state and receipt['currentStopped'] == inactive
assert all(active[key] == value for key, value in final.items())
assert stopped['importOperationId'] is None
assert imported['importOperationId'] == active['importOperationId'] == record['activationIntent']['importOperationId']
assert initial['importOperationId'] != active['importOperationId']
assert record['stopReceipt'] == digest(record['intent']) == record['activationIntent']['stopReceiptSha256']
assert record['activationReceipt'] == digest(record['activationIntent'])
assert read('verified/other-endpoint.json') == {
    'rejected': True, 'operationId': record['operationId'], 'stillStopped': True,
}
denial = read('verified/ordinary-denial.json')
assert denial['privilegedReviewDenied'] and denial['service'] == active['originalService']
assert active['service']['ActiveState'] == active['originalService']['ActiveState'] == 'active'
assert active['service']['UnitFileState'] == active['originalService']['UnitFileState'] == 'enabled'
assert int(active['service']['MainPID']) > 0 and active['service']['MainPID'] != active['originalService']['MainPID']
assert active['executable'] == '/usr/bin/yofc-management-agent'
assert (ROOT / 'initial/gateway-id').read_text() != (ROOT / 'verified/gateway-id').read_text()

ca, csr, leaf = (ROOT / 'verified' / name for name in ('issuer.pem', 'original.csr', 'signed.pem'))
subprocess.run(['openssl', 'req', '-in', csr, '-verify', '-noout'], check=True)
subprocess.run(['openssl', 'verify', '-purpose', 'sslclient', '-CAfile', ca, leaf], check=True)
installed = (ROOT / 'verified/installed-identity.txt').read_text().splitlines()
assert public_sha('req', csr) == public_sha('x509', leaf) == installed[0].split()[0]
fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(leaf.read_text())).hexdigest()
assert fingerprint == active['bundle']['fingerprint'] == installed[1].split()[0]
assert installed[2] == '600 root:root'
assert hashlib.sha256(csr.read_bytes()).hexdigest() == active['bundle']['csrSha256']
admission = read('verified/agent-preflight.json')
assert admission['remoteEnabled'] is False and admission['transactionsSettled'] is True and admission['executions'] == {}
assert read('verified/registered.json') == read('verified/r163b-history-final.json') == {
    'id': 'r163b-history', 'bindingGeneration': 1, 'online': False, 'certificateSha256': fingerprint,
}
print('R163 receipt and public identity verification passed')
