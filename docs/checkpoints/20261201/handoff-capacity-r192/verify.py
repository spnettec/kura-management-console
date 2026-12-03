"""Check the installed R192 fixed handoff scene by original operation IDs."""
import json
from pathlib import Path


base = Path(__file__).resolve().parent


def load(name):
    return json.loads((base / (name + '.json')).read_text())


full, archive, adopted, fresh, cold = (load('browser-' + phase) for phase in
    ('fill', 'archive', 'adopt-local', 'readmit', 'cold-read'))
assert all(record['pass'] for record in (full, archive, adopted, fresh, cold))
old_ids = [choice['ids'] for choice in full['choices']]
assert len(old_ids) == 32 and all(choice['retired'] for choice in full['choices'])
assert all(len({row[key] for row in old_ids}) == 32 for key in ('handoffId', 'publicationId', 'startOperationId'))
assert all(len({row[key] for row in old_ids}) == 1 for key in ('preparationId', 'verificationId'))
original = old_ids[0]['handoffId']
assert archive['archive'] == adopted['archive'] == cold['archive']
assert archive['archive']['operationId'] == original and archive['archive']['state'] == 'ARCHIVE_RECORDED'
assert not cold['requests']
denied = load('refused-original')
assert denied['ids'] == full['refused']['ids']
assert denied['rootState'] == 'NOT_ADMITTED' and denied['gwtState'] == 'NOT_DISPATCHED'
assert not any(denied[field] for field in ('grantRecorded','publicationRecorded','startupRecorded'))
assert denied == load('refused-original-cold')
new, = fresh['choices']
assert new['retired'] and new['ids']['handoffId'] != denied['ids']['handoffId']
assert all(new['ids'][key] == old_ids[0][key] for key in ('preparationId','verificationId'))
assert fresh['browserHistory'] == {'before':32, 'after':32, 'closure':denied['ids']['handoffId'],
    'current':new['ids']['handoffId']}
before, released, restored, restarted = (load(name) for name in
    ('full-native','archived-native','readmitted-native','cold-native'))
assert [phase['summedActive'] for phase in (before, released, restored, restarted)] == [32, 31, 32, 32]
assert [len(phase['handoffs']) for phase in (before, released, restored, restarted)] == [32, 32, 33, 33]
assert set(before['handoffs']) == set(before['retired']) == {row['handoffId'] for row in old_ids}
assert before['requests'] == {row['handoffId']:row for row in old_ids}
assert not before['archiveKeys'] and released['archiveKeys'] == restored['archiveKeys'] == [['handoffs', original]]
assert set(restored['handoffs']) == set(restored['retired']) == set(before['handoffs']) | {new['ids']['handoffId']}
for key in ('requests', 'handoffs', 'retired'):
    assert before[key] == released[key] == {
        ident:value for ident,value in restored[key].items() if ident!=new['ids']['handoffId']}
for key in ('root','boot','main','leaseInode','source','agentInvocation','operations'):
    assert before[key] == released[key] == restored[key]
assert restored['main'] != restarted['main']
assert {key:val for key,val in restored.items() if key!='main'} == {
    key:val for key,val in restarted.items() if key!='main'}
payloads = [row.split('\t') for row in (base/'installed-payload.tsv').read_text().splitlines()
            if row.startswith('PAYLOAD\t')]
assert len(payloads) == len({row[3] for row in payloads}) == 273
codes = dict(row.split() for row in (base/'exit-codes.tsv').read_text().splitlines())
for step in ('install','installed-payload','browser-fill','refused-original-fence','browser-archive','browser-adopt-local',
             'browser-readmit','readmitted-original-continuity','restart-main','browser-cold-read','cold-native-continuity',
             'refused-original-cold','guest-staging-cleanup','park'):
    assert codes[step] == '0', step
print('R192 verified: current installed capacity 32→31→32, signed original denial, same-Root readback, 273 payloads')
