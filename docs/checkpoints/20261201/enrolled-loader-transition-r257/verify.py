"""Check sanitized R257 evidence without contacting a gateway or center."""
import json
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent

def read(name):
    return (root / name).read_text()

def document(name):
    return json.loads(read(name))

def status_rows(phase):
    return [line.split('|') for line in read(f'{phase}-task-rows.txt').strip().splitlines()]

bound, offline, online = [document(name + '-center.json') for name in ['bound', 'restored-off', 'restored-on']]
keys = ('id', 'bindingGeneration', 'certificateSha256')
assert all(record[key] == bound[key] for key in keys for record in (offline, online))
assert bound['bindingGeneration'] == 1
assert bound['online'] is True and offline['online'] is False and online['online'] is True
assert bound['kuraAvailable'] is True and online['kuraAvailable'] is True
before, after = [read(phase + '-registration.txt').strip().split('|') for phase in ('before','after')]
assert before[:3] == after[:3] == [bound['id'], '1', bound['certificateSha256']]
assert before[3] and after[3] and before[3] != after[3]
old, new = status_rows('before'), status_rows('after')
assert len(old) == 1 and len(new) == 3
assert old[0] in new
assert all(row[1] == 'SUCCEEDED' and row[3] == '1' for row in new)
assert len({row[0] for row in new}) == 3
dispatched = [json.loads(line) for line in read('mixed-dispatch.jsonl').splitlines()]
operations = {'agent.status': '1', 'kura.snapshot.list': '3'}
assert len(dispatched) == len(operations)
assert {row['operation'] for row in dispatched} == set(operations)
assert all(row['accepted'] == 202 for row in dispatched)
assert {row[0]: row[2] for row in new if row not in old} == {
    row['id']: operations[row['operation']] for row in dispatched
}
assert read('before-db-key-check.txt') == read('after-db-key-check.txt')
assert read('before-center-state.txt') == read('after-center-state.txt')
assert read('center-process-before-activation.txt') == read('center-process-after-activation.txt')
assert read('identity-in.txt') == read('original-csr.log')
proof = document('retention-summary.json')
assert proof['enrollment']['requestId'] == read('request-id').strip()
assert proof['enrollment']['bindingGeneration'] == 1
assert proof['business_inputs'] == ['results.sqlite','results.sqlite-wal']
inventory = proof['inventory']
assert inventory['executionStates'] == {'SUCCEEDED': 1}
assert inventory['unresolvedExecutions'] == 0 and inventory['replayPerformed'] is False
assert inventory['recordsChanged'] is False and proof['native_uid'] > 0 and proof['no_new_privileges'] is True
loader = proof['loader']
assert loader['previous']['coreLoaderSha256'] != loader['incoming']['coreLoaderSha256']
assert loader['previous']['jarSha256'] == loader['incoming']['jarSha256']
assert set(proof['signed_core']) == {'ready','brokers-resumed','configured','runtime-data-handoff'}
assert set(proof['records']) == {'intent','admitted','result'}
config = read('joint-agent-configure.log').splitlines()
status = [json.loads(line) for line in config if line.startswith('{')]
assert status == [dict(schemaVersion=1, requestId=proof['operation'], state='APPLIED',
                       unitStarted=False, replayed=False)] * 2
assert '37 preserved original file checks' in config
assert 'foreign enrollment exit=1' in read('joint-prepare.log')
assert read('installed-payload.log').count('PAYLOAD\t') == 265
assert 'Recovery HTTPS 200' in read('legal-main.log')
assert re.search(r'^Ran 125 tests',read('arm64-regression.log'),re.M)
entries = dict(line.split('\t') for line in read('exit-codes.tsv').splitlines())
assert all(entries.get(step) == '0' for step in ('enroll', 'arm64-regression', 'arm64-package',
    'joint-core-unpack', 'joint-core-configure', 'joint-agent-unpack',
    'joint-agent-configure', 'off-after-activation', 'online-after-activation',
    'tasks-after-activation', 'original-csr'))
print('R257 verified original CSR, binding, database/WAL evidence, four signed Core phases, '
      'three successful center tasks, and 265 installed payloads.')
