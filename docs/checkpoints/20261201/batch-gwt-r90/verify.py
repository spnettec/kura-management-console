from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess


root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text()


def document(name):
    return json.loads(read(name))


def leaf_and_csr(leaf, csr):
    spki_pem = subprocess.check_output(['openssl', 'x509', '-in', root / leaf, '-pubkey', '-noout'])
    csr_pem = subprocess.check_output(['openssl', 'req', '-in', root / csr, '-pubkey', '-noout'])
    assert spki_pem == csr_pem
    der = subprocess.check_output(['openssl', 'x509', '-in', root / leaf, '-outform', 'DER'])
    return hashlib.sha256(der).hexdigest(), spki_pem


initial, initial_key = leaf_and_csr('signed.pem', 'original.csr')
renewed, renewed_key = leaf_and_csr('r90-gateway-renewal.pem', 'r90-gateway-renewal.csr')
assert renewed != initial and initial_key != renewed_key
assert read('gateway-original-request-id.txt').strip() != read('gateway-renewal-request-id.txt').strip()

summary = document('current-batch.json')
assert summary == document('historical-batch.json') and summary['state'] == 'APPLIED'
assert len(set(summary['decisionApproverIds'])) == 2
assert len(summary['entries']) == 2
assert summary['operationId'] == read('operation.txt').strip()
assert (root / 'historical-public.tar').read_bytes() == (root / 'current-public.tar').read_bytes()
entry, = (entry for entry in summary['entries'] if entry['id'] == 'r90-gateway')
receipt = document('r90-gateway-current-receipt.json')
witness = document('r90-witness-current-receipt.json')
assert receipt['receiptVersion'] == witness['receiptVersion'] == 2
assert receipt['operationId'] == entry['renewal']['operationId'] != witness['operationId']
applied = document('gwt-renewal-original-observation.json')
assert applied['observedFromGwt'] and applied['state'] == receipt['state'] == 'APPLIED'
assert applied['previousBindingGeneration'] == receipt['previousBindingGeneration'] == 1
assert applied['bindingGeneration'] == receipt['bindingGeneration'] == 2
assert applied['previousCertificateSha256'] == receipt['previousCertificateSha256'] == initial
assert applied['certificateSha256'] == receipt['certificateSha256'] == renewed
assert applied['requestId'] == read('gateway-renewal-request-id.txt').strip()
assert applied['operationId'] == read('gwt-renewal-operation-id.txt').strip()
assert receipt['operationId'] in read('renew-apply.log')

phases = ('before', 'before-renewal', 'pre-apply', 'applied', 'after', 'parked')
guest = {phase: read(f'{phase}-guest.txt').splitlines() for phase in phases}
assert all(guest[phase][:6] == guest['before'][:6] for phase in phases)
assert guest['before-renewal'] == guest['pre-apply']
assert guest['before-renewal'][6] != guest['applied'][6] == guest['after'][6] == guest['parked'][6]
assert guest['pre-apply'][7] == guest['applied'][7]
assert guest['pre-apply'][8] != guest['applied'][8]
assert "'enabled': False" in guest['applied'][7] and "'enabled': True" in guest['after'][7]
assert "'enabled': False" in guest['parked'][7] and not any('ino:' in line for line in guest['parked'])
assert re.search(r'\bino:(\d+)', guest['before'][-1])[1] != re.search(r'\bino:(\d+)', guest['after'][-1])[1]

rows = {phase: next(csv.reader(read(f'{phase}-pg.csv').splitlines())) for phase in phases}
assert all(row[0] == 'r90-gateway' and row[6] == 't' for row in rows.values())
assert rows['before'][1:3] == [initial, '1'] and rows['after'][1:3] == [renewed, '2']
assert rows['applied'][3:6] == ['', 'f', 'f']
assert rows['before-renewal'][4] == rows['pre-apply'][4] == 'f'
assert rows['before'][3] != rows['after'][3]
assert rows['before'][4:6] == rows['after'][4:6] == ['t', 't']
assert document('gateway-online.json')['certificateSha256'] == initial
assert document('gateway-renewed-online.json')['certificateSha256'] == renewed
assert document('gateway-renewed-online.json')['online'] and document('gateway-renewed-online.json')['kuraAvailable']
with (root / 'tasks-pg.csv').open(newline='') as stream:
    tasks = {t['id']: t for t in csv.DictReader(stream)}
assert len(tasks) == 2
for phase in ('before','after'):
    start, finish = map(json.loads, read(f'{phase}-task-receipts.jsonl').splitlines())
    assert start['id'] == finish['id'] and start['httpStatus'] == 202
    assert finish['state'] == tasks[finish['id']]['state'] == 'SUCCEEDED'
    assert tasks[finish['id']]['dispatch_epoch'] == rows[phase][3]
centers = ('historical','current-before-read','current-after-read')
assert len({read(f'{p}-database.sha256').split()[0] for p in centers}) == 1
assert len({read(f'{p}-root.txt') for p in centers}) == 1
print('One installed test gateway, two generations, distinct connection epochs, two successful status queries.')
print('GWT applied the original version-2 batch receipt with the remote channel off.')
print('Historical and current center state Root, database and public archive matched.')
