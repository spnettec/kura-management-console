from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import tarfile


root = Path(__file__).resolve().parent


def document(name):
    return json.loads((root / name).read_bytes())


def sha(value):
    return hashlib.sha256(value).hexdigest()


def digest_file(name):
    return sha((root / name).read_bytes())


def leaf_digest(file):
    return sha(subprocess.check_output(['openssl', 'x509', '-in', root / file, '-outform', 'DER']))


for artifact in ('batch', 'signing'):
    assert document(f'historical-{artifact}.json') == document(f'current-{artifact}.json')
signing = document('current-signing.json')
batch = document('current-batch.json')
request = (root / 'operation.txt').read_text().strip()
assert signing['operationId'] == batch['operationId'] == request
assert signing['manifestSha256'] == batch['signingManifestSha256'] == digest_file('public-manifest.json')
assert batch['state'] == 'APPLIED' and batch['approvedCount'] == 2
with (root / 'accounts.csv').open(newline='') as stream:
    admins = {r['id'] for r in csv.DictReader(stream) if r['role'] == 'admin' and r['tenant_id'] == 'yofc'}
assert len(admins) == 2 and set(batch['decisionApproverIds']) == admins
assert len({item['renewal']['operationId'] for item in batch['entries']}) == 2

assert (root / 'historical-public.tar').read_bytes() == (root / 'current-public.tar').read_bytes()
with tarfile.open(root / 'current-public.tar') as archive:
    assert archive.getnames() == ['manifest.json', *(entry['path'] for entry in signing['entries'])]
    for entry in signing['entries']:
        pem = archive.extractfile(entry['path']).read()
        source = root / (entry['id'] + '-renewal.csr')
        assert pem.strip() == source.read_bytes().strip() and b'PRIVATE KEY' not in pem
        der = subprocess.check_output(['openssl', 'req', '-outform', 'DER'], input=pem)
        assert sha(der) == entry['csrSha256']

with (root / 'current-after-read-gateway-pg.csv').open(newline='') as stream:
    gateways = {g['id']: g for g in csv.DictReader(stream)}
for row in batch['entries']:
    gateway = row['id']
    receipt = document(f'{gateway}-current-receipt.json')
    assert receipt == document(f'{gateway}-historical-receipt.json')
    assert receipt['receiptVersion'] == 2 and receipt['state'] == 'APPLIED'
    assert receipt['operationId'] == row['renewal']['operationId']
    assert receipt['previousBindingGeneration'] == 1 and receipt['bindingGeneration'] == 2
    assert receipt['previousCertificateSha256'] == leaf_digest(f'{gateway}-initial.pem')
    assert receipt['certificateSha256'] == leaf_digest(f'{gateway}-renewal.pem') == row['certificateSha256']
    assert gateways[gateway]['certificate_sha256'] == receipt['certificateSha256']
    assert gateways[gateway]['binding_generation'] == '2' and gateways[gateway]['leaf_only'] == 't'

phases = ('historical', 'current-before-read', 'current-after-read')
assert len({(root / f'{phase}-database.sha256').read_text().split()[0] for phase in phases}) == 1
assert len({(root / f'{phase}-root.txt').read_bytes() for phase in phases}) == 1
assert len({(root / f'{phase}-gateway-pg.csv').read_bytes() for phase in phases}) == 1
counts = Counter((item['role'], item.get('method', 'GET'), item['code']) for item in document('current-access.json'))
assert counts == {
    ('anonymous', 'GET', 401): 5, ('viewer', 'GET', 403): 5, ('operator', 'GET', 403): 5,
    ('other', 'GET', 404): 5, ('admin', 'POST', 404): 4,
}
print('Center Root and retained data match across the upgrade and read-only checks.')
print('Both generation-2 receipts agree and the original CSR archive matches byte-for-byte.')
print('Four role-specific denial sets and four retired writes verified.')
