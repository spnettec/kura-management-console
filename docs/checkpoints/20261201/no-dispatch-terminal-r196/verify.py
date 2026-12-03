import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def text(name):
    return (HERE / name).read_text()


def read(name):
    return json.loads(text(name+'.json'))


before, upgraded, stopped, archived, cold = (
    read(step + '-native') for step in
    ('before-upgrade','after-upgrade','confirmed-terminal','archived','cold')
)
assert before == upgraded
assert before['original'] is None and upgraded['original'] is None
assert stopped['original']['state'] == archived['original']['state'] == cold['original']['state'] == 'NOT_ADMITTED'
assert stopped['original']['senderActive'] == 1
assert archived['original']['senderActive'] == cold['original']['senderActive'] == 0
assert stopped['original']['archiveKeys'] == []
assert archived['original']['archiveKeys'] == [['sender-admissions', stopped['original']['admission']]]
for field in ('root','data','boot','leaseInode','sender','key','provisioned','receipts','anchor','noNativeOperations'):
    assert all(entry[field] == before[field] for entry in (upgraded,stopped,archived,cold))
assert before['noNativeOperations'] and len(before['receipts']) == 64
for field in ('operation','admission','local','root','owningIntent','target'):
    assert all(entry['original'][field] == stopped['original'][field] for entry in (archived,cold))
assert stopped['original']['owningIntent'] is False
assert cold['main'] != archived['main']
assert {key: entry for key,entry in cold.items() if key != 'main'} == {
    key: entry for key,entry in archived.items() if key != 'main'
}

request = read('first-dispatch')
assert request == read('browser-seed')['original']
assert request['http'] == 200
assert request['tags'] == ['NOT_ADMITTED','ROOT_ADMISSION_CLOSED','ORIGINAL_ADMISSION_CLOSED']
assert [step['method'] for step in read('browser-seed')['mutations']].count('createBackup') == 1
assert request['id'] == stopped['original']['operation']
warm_ui, cold_ui = read('browser-archive'), read('browser-cold')
assert warm_ui['pass'] and cold_ui['pass']
assert warm_ui['original'] == cold_ui['original'] == request['id']
assert warm_ui['archiveId'] == cold_ui['archiveId']
assert [step['method'] for step in warm_ui['mutations']].count('archiveRecord') == 1
assert all(step['method'] in ('getArchive','getOperation','listArchives') for step in cold_ui['mutations'])

assert 'Tests run: 16, Failures: 3' in text('baseline-regression.txt')
assert 'Tests run: 50, Failures: 0, Errors: 0, Skipped: 0' in text('targeted-tests.txt')
assert 'Tests run: 517, Failures: 0, Errors: 0, Skipped: 0' in text('candidate-tests.txt')
assert 'Tests run: 44, Failures: 0, Errors: 0, Skipped: 0' in text('candidate-tests.txt')
assert 'BUILD SUCCESS' in text('candidate-tests.txt')
assert 'paired-installed-candidate-payload\t0' in text('exit-codes.tsv')
assert 'cold-proof-continuity\t0' in text('exit-codes.tsv')
assert len(text('final-installed-payload.tsv').splitlines()) == 274
assert ' exited 0 false r196-no-dispatch-terminal' in text('park.log')
assert text('preserved-after.txt') == text('preserved-before.txt') + 'r190_root=246:12555351\n'
assert text('r21-before.txt') == text('r21-after.txt')
print('R196 verified: durable scoped rejection, signed archive and same-Root cold read')
