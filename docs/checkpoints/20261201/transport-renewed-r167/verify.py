"""Recheck the published renewal, transport replacements and retained tasks."""
import hashlib
import json
import ssl
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


initial = read('registration')
identity = initial['receipt']
center = read('center-original-renewal-approval')
renew = read('gwt-renewal-original-observation')
assert initial['registerStatus'] == 201 and initial['onlineBeforeBind'] is False
public = read('center-public-renewal-receipt')
assert all(center[k] == v for k, v in public.items() if k != 'schema')
assert center['state'] == renew['state'] == 'APPLIED'
assert center['operationId'] != renew['operationId']
for k in ('previousCertificateSha256', 'certificateSha256', 'previousBindingGeneration', 'bindingGeneration'):
    assert center[k] == renew[k]
assert renew['previousCertificateSha256'] == identity['certificateSha256']
assert renew['previousBindingGeneration'] == identity['bindingGeneration'] == 1
assert renew['bindingGeneration'] == 2 and renew['certificateSha256'] != identity['certificateSha256']
assert renew['requestId'] != (HERE / 'request-id').read_text().strip()
for name, gen, online in (('bound', 1, True), ('first-on', 1, True), ('before-renew', 1, False),
                          ('renewed-alias', 2, True), ('renewed-off', 2, False),
                          ('second-on', 2, True), ('final-off', 2, False)):
    observed = read(name + '-center')
    assert observed['id'] == identity['id']
    assert observed['bindingGeneration'] == gen
    assert observed['certificateSha256'] == (identity if gen == 1 else renew)['certificateSha256']
    assert observed['online'] is online
    if online:
        assert observed['kuraAvailable'] is True

first, second = (read(phase + '-result') for phase in ('first', 'second'))
assert first['schemaVersion'] == 2 and second['schemaVersion'] == 3
assert first['requestId'] != second['requestId']
assert second['previousPublication'] == {
    'schemaVersion': 1, 'requestId': first['requestId'],
    'sha256': hashlib.sha256((HERE / 'first-result.json').read_bytes()).hexdigest(),
}
for phase, gen, port, result in (('first', 1, 28444, first), ('second', 2, 18444, second)):
    current = read(phase + '-transport')
    status = read(phase + '-status')
    assert current['requestId'] == result['requestId'] == status['requestId']
    assert status['state'] == 'APPLIED' and status['currentReadiness'] == 'READY'
    assert current['originalEndpoint'] == result['config']['originalEndpoint'] == 'https://127.0.0.1:18444'
    assert current['endpoint'] == result['config']['endpoint'] == f'https://127.0.0.1:{port}'
    assert result['retainedEnrollment']['bindingGeneration'] == result['config']['minimumBindingGeneration'] == gen
    assert result['retainedBusiness']['inventory']['executionStates'] == {'SUCCEEDED': 3}
    sockets = (HERE / (phase + '-socket.txt')).read_text()
    assert f':{port} uid:' in sockets and '/kura-management-agent-v2.service' in sockets
assert read('renewed-current') == read('first-transport')
assert ':28444 uid:' in (HERE / 'renewed-alias-socket.txt').read_text()
assert first['retainedBusiness']['inventory'] == second['retainedBusiness']['inventory']
assert first['config']['identityReceiptSha256'] != second['config']['identityReceiptSha256']
inspected = read('renewed-inspection')
assert [entry['bindingGeneration'] for entry in inspected['candidates']] == [2, 1]
assert set(inspected['renewals']) == {renew['operationId']}
for record, candidate in zip((second, first), inspected['candidates'], strict=True):
    assert record['config']['identityReceiptSha256'] == candidate['receiptSha256']
    assert record['retainedEnrollment']['requestId'] == candidate['requestId']
preserved = (HERE / 'renewed-history-preserved.txt').read_text().splitlines()
assert len(preserved) == int((HERE / 'renewed-files.txt').read_text().split()[0])
assert all(row.endswith(': OK') for row in preserved)
assert sum('/renewals/' + renew['operationId'] in row for row in preserved) == 3
assert (HERE / 'tasks-before.txt').read_bytes() == (HERE / 'tasks-after.txt').read_bytes()
assert (HERE / 'first-receipt-preserved.txt').read_text().splitlines() == [
    'intent.json: OK', 'result.json: OK', 'published.json: OK',
]
previous=read('previous-status')
assert previous['requestId']==first['requestId'] and previous['state']=='APPLIED'
assert previous['currentReadiness']=='REFUSED'
keys=[]
for stem, expected in (('first',identity['certificateSha256']),('renewed',renew['certificateSha256'])):
    csr, leaf = (HERE / (stem + ext) for ext in ('.csr', '.pem'))
    subprocess.run(['openssl','req','-in',csr,'-verify','-noout'],check=True)
    subprocess.run(['openssl','verify','-purpose','sslclient','-CAfile',HERE/'client-ca.pem',leaf],check=True)
    public=subprocess.check_output(['openssl','req','-pubkey','-noout','-in',csr])
    assert public==subprocess.check_output(['openssl','x509','-pubkey','-noout','-in',leaf])
    assert hashlib.sha256(ssl.PEM_cert_to_DER_cert(leaf.read_text())).hexdigest()==expected
    keys.append(public)
assert keys[0]!=keys[1]
print('R167 second-generation mTLS, retained renewal material and original tasks verified')
