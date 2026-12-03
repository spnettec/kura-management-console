"""Verify the R191 installed browser evidence and separately reported Root model results."""
import json
from pathlib import Path


EVIDENCE = Path(__file__).resolve().parent


def load(name):
    return json.loads((EVIDENCE / (name + '.json')).read_text())


steps = [json.loads(line) for line in (EVIDENCE / 'steps.jsonl').read_text().splitlines()]
events = [row for row in steps if row['phase'] == 'rollover']
assert [row['event'] for row in events] == ['issue-handoff', 'revoke-original'] * 2
first, second = events[0]['operation'], events[2]['operation']
assert first != second and [row['operation'] for row in events] == [first, first, second, second]
assert [row for row in steps if row['phase'] != 'rollover'] == [
    {'phase': 'adopt-local', 'event': 'adopt-confirmed-original-archive', 'operation': first}]
before, warm, cold = (load(name) for name in ('post-rollover-native', 'archived-native', 'cold-native'))
assert before['root'] == warm['root'] == cold['root'] == '1048610:12570604'
assert [phase['summedActive'] for phase in (before, warm, cold)] == [2, 1, 1]
assert set(before['handoffs']) == set(before['retired']) == {first, second}
assert not before['archiveKeys'] and warm['archiveKeys'] == cold['archiveKeys'] == [['handoffs', first]]
assert {row['action'] for row in before['operations'].values()} == {'generation-prepare', 'generation-backup-verify'}
assert {k: v for k, v in before.items() if k not in {'archiveKeys', 'summedActive'}} == {
    k: v for k, v in warm.items() if k not in {'archiveKeys', 'summedActive'}}
assert before['main'] == warm['main'] and warm['main'] != cold['main']
assert {k: v for k, v in warm.items() if k != 'main'} == {k: v for k, v in cold.items() if k != 'main'}
proofs = [load('browser-' + phase) for phase in ('archive', 'adopt-local', 'cold-read')]
assert all(report['pass'] for report in proofs)
assert all(report['archive'] == proofs[0]['archive'] for report in proofs)
assert proofs[0]['archive']['operationId'] == first
assert proofs[0]['archive']['state'] == 'ARCHIVE_RECORDED' and not proofs[-1]['requests']
assert load('browser-rollover-before-relay')['requests'] == []
assert 'EEXIST' in (EVIDENCE / 'runner-rollover-wired.log').read_text()
assert (EVIDENCE / 'gwt-rollover.png').stat().st_size > 0
assert 'kura_key_service.Failure: CAPACITY' in (EVIDENCE / 'baseline.log').read_text()
assert 'Ran 23 tests' in (EVIDENCE / 'capacity-regression.log').read_text()
gwt = (EVIDENCE / 'gwt-build-summary.txt').read_text()
assert all(f'Tests run: {count}, Failures: 0, Errors: 0, Skipped: 0' in gwt for count in (44, 514))
payloads = [line.split('\t') for line in (EVIDENCE / 'installed-payload.tsv').read_text().splitlines()
            if line.startswith('PAYLOAD\t')]
assert len(payloads) == len({row[3] for row in payloads}) == 273
assert {row[1] for row in payloads} == {'core', 'networking', 'gwt', 'deployment', 'wires', 'cloud', 'agent'}
codes = dict(line.split() for line in (EVIDENCE / 'exit-codes.tsv').read_text().splitlines())
for action in ('capacity-regression', 'core-package-check', 'gwt-package-check', 'install',
               'installed-key-service', 'rollover-original-root-read', 'restart-main',
               'cold-native-continuity', 'park', 'cleanup'):
    assert codes[action] == '0', action
for action in ('baseline', 'browser-rollover', 'browser-rollover-wired'):
    assert codes[action] == '1', action
print('R191 verified: 23 capacity tests, 558 GWT tests, two installed grants, same-Root archive, 273 payloads')
