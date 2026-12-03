"""Verify the retained R193 recovery evidence without starting a service."""
import json
from pathlib import Path


BASE = Path(__file__).resolve().parent


def text(name):
    return (BASE / name).read_text()


def read_json(name):
    return json.loads(text(name + '.json'))


before = read_json('browser-prepare')
dispatch = read_json('browser-complete')
cold = read_json('browser-original-cold')
assert before['pass'] and cold['pass'] and not dispatch['pass']
assert before['installationId'] == dispatch['installationId'] == cold['installationId']
assert before['bootstrapFingerprint'] == dispatch['bootstrapFingerprint']
assert [row['kind'] for row in before['actions']] == ['pair', 'csr', 'import']
assert [row['kind'] for row in dispatch['actions']] == ['pair', 'initialize']
assert cold['actions'] == [['POST', '/api/v1/auth/login']]
initial = dispatch['actions'][1]
assert not initial['privateKeySent']
assert cold['initialization'] == {'operationId': initial['id'], 'state': 'APPLIED', 'observedConfiguration': True}
assert cold['csr']['requestId'] == before['original']['requestId'] == initial['requestId']
assert cold['csr']['state'] == 'INSTALLED' and cold['csr']['installationOperationId'] == initial['id']
assert cold['csr']['certificateFingerprint'] == before['original']['certificateFingerprint']
assert cold['csr']['importId'] == before['original']['importId'] and cold['csr']['importState'] == 'APPLIED'
assert text('bootstrap-before.tsv') == text('bootstrap-restored.tsv')
assert text('bootstrap-without-cert.tsv') == text('missing-before-start.tsv') == text('missing-after-start.tsv')
assert text('substitute-before-start.tsv') == text('substitute-after-start.tsv')
original_der, original_key, foreign_der, foreign_key = [
    line.split()[1] for line in text('replacement-public-comparison.tsv').splitlines()]
assert original_key == foreign_key and original_der != foreign_der
assert original_der == before['bootstrapFingerprint']
assert 'bootstrap identity changed' in text('substitute-published-server.log')
assert all('published bootstrap identity is incomplete or requires review' in text(stage + '-published-server.log')
           for stage in ('missing', 'substitute'))
assert text('db-before.tsv').strip() == 'public_tables_before_setup\t0'
for name in ('root.txt', 'configured-stamps.tsv', 'original-private-stamps.tsv',
             'selection.json', 'original-receipt.json', 'db.txt', 'public-tls.tsv'):
    assert text('configured-before-restart-' + name) == text('configured-after-restart-' + name), name
assert text('configured-before-restart-process.tsv') != text('configured-after-restart-process.tsv')
assert all(text(name) == 'root=39:12577335 mode=700 uid=999\n' for name in
           ('root-baseline.txt', 'root-restored.txt', 'configured-after-restart-root.txt'))
assert text('configured-after-restart-db.txt').splitlines()[:2] == [
    before['installationId'] + '|' + initial['id'], 'r193-installer-admin|r193-tenant|admin']
assert text('configured-after-restart-public-tls.tsv').split()[1] == cold['csr']['certificateFingerprint']
assert 'the installer credential is retired' in text('retired-credential.log')
codes = dict(row.split() for row in text('exit-codes.tsv').splitlines())
for name in ('scene-and-current-payload', 'browser-prepare', 'original-restoration', 'same-root-cold-setup-listener',
             'original-installed-roots', 'configured-cold-native-continuity', 'browser-cold-original-only',
             'park-center-and-db'):
    assert codes[name] == '0', name
for name in ('missing-published-credential-read-refused', 'missing-published-start-refused',
             'substitute-published-credential-read-refused', 'substitute-published-start-refused',
             'browser-original-csr-initialize', 'original-bootstrap-credential-retired'):
    assert codes[name] == '1', name
assert len(text('parked.tsv').splitlines()) == 2
assert all(row.split()[2:4] == ['exited', '0'] for row in text('parked.tsv').splitlines())
print('R193 verified: two published-credential refusals, exact Root restoration, original CSR and initialization')
