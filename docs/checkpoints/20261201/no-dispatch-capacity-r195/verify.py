import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def text(name):
    return (HERE / name).read_text()


def read(name):
    return json.loads(text(name + '.json'))


rows = [line.split('\t') for line in text('dispatches.tsv').splitlines()]
assert list(range(1,67)) == [int(row[0]) for row in rows]
assert all(row[2] == '200' for row in rows)
identities = [row[1] for row in rows]
assert len(set(identities)) == 66
first, limit, independent = (identities[index] for index in (0, 64, 65))
denied = 'NOT_DISPATCHED,SERVER_NO_DISPATCH'
assert all(row[3] == denied for row in rows[:64])
assert rows[64][3] == 'UNKNOWN' and rows[65][3] == denied

seed, full, archived, released, cold = (
    read(phase + '-native') for phase in ('seed','full','archived','readmitted','cold')
)
assert [state['active'] for state in (seed,full,archived,released,cold)] == [1,64,63,64,64]
assert set(full['receipts']) == set(identities[:64])
assert all(stamps['kind'] == 'LEGACY' for stamps in full['receipts'].values())
assert full['receipts'] == archived['receipts'] == {
    identity: stamps for identity, stamps in released['receipts'].items() if identity != independent
}
assert released['receipts'][independent]['kind'] == 'GENERATION'
assert {name: value for name, value in full['receipts'][first].items() if name != 'kind'} == seed['receipts'][first]
assert not full['archives'] and not full['senderIds']
assert archived['archives'] == released['archives'] == cold['archives']
fence = archived['archives'][first]
assert fence['state'] == 'NOT_ADMITTED' and fence['purpose'] == 'yofc.kura.sender-private-no-dispatch.v1'
assert archived['senderIds'] == released['senderIds'] == cold['senderIds'] == [fence['id']]
assert all(state['unrecorded'] == limit and limit not in state['receipts'] for state in (full,archived,released,cold))
assert all(not state['operations'] for state in (seed,full,archived,released,cold))
for field in ('root','boot','dataRoot','anchor','credentials','leaseInode','agentInvocation'):
    assert all(state[field] == cold[field] for state in (seed,full,archived,released))
assert released['main'] != cold['main']
assert {key: value for key, value in released.items() if key != 'main'} == {
    key: value for key, value in cold.items() if key != 'main'
}

for phase in ('seed','limit-read','archive','readmit','cold'):
    assert read('browser-' + phase)['pass']
limit_read = read('browser-limit-read')
assert limit_read['blocked'] == limit and limit_read['blockedRead'] == ['UNKNOWN']
assert read('browser-archive')['archiveId'] == fence['id']
assert read('browser-readmit')['independent'] == independent
cold_browser = read('browser-cold')
assert cold_browser['sameArchive'] == fence['id']
assert cold_browser[first] == ['NOT_DISPATCHED','SERVER_NO_DISPATCH']
assert cold_browser[limit] == ['UNKNOWN']
assert cold_browser[independent] == ['NOT_DISPATCHED','ARCHIVE_PREVIEW']
for phase in (limit_read,cold_browser):
    assert all(entry['method'] in ('listArchives','getArchive','getOperation') for entry in phase['mutations'])

assert text('r190-after.txt') == text('r190-before.txt') + 'root=246:12555351\n'
assert text('r21-before.txt') == text('r21-after.txt')
assert ' exited 0 false r195-no-dispatch-capacity' in text('park.log')
assert text('exit-codes.tsv').endswith('protected-scene-identities\t0\n')
print('R195 verified: independent not-dispatched quota, confirmed metadata fence, cold originals')
