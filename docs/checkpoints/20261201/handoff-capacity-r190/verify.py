"""Verify R190 real browser capacity, archiving and original file continuity."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read(name):
    return json.loads((BASE / (name + '.json')).read_text())


full, archive, adopt, first_readmit, readmit, cold = (read('browser-' + name) for name in
    ('fill-resume', 'archive', 'adopt-local', 'readmit-first', 'readmit', 'cold-read'))
assert all(report['pass'] for report in (full, archive, adopt, cold))
assert not first_readmit['pass'] and not readmit['pass']
records = [choice['ids'] for choice in full['choices']]
assert len(records) == 32 and all(choice['retired'] for choice in full['choices'])
assert all(len({row[key] for row in records}) == 32 for key in
           ('handoffId', 'publicationId', 'startOperationId'))
assert len({row['preparationId'] for row in records}) == 1
assert len({row['verificationId'] for row in records}) == 1
original = records[0]['handoffId']
refused = full['refused']['ids']['handoffId']
attempts = read('original-sender-read')
assert attempts['full']['originalId'] == refused
assert attempts['full']['senderAttemptFiles'] == ['complete', 'intent.json', 'namespace.json']
assert attempts['full']['senderAttempt']
for key, browser in (('afterRootArchive', first_readmit), ('afterGwtArchiveAdoption', readmit)):
    request, = browser['requests']
    assert request == {'method': 'issue-handoff', 'operation': attempts[key]['originalId']}
    assert attempts[key]['senderAttempt'] is None and not attempts[key]['senderAttemptFiles']
assert len({row['originalId'] for row in attempts.values()} | {original}) == 4
for row in attempts.values():
    assert not row['localHandoff'] and not row['localNoDispatch']
    assert not row['rootReservations'] and not row['rootGrant']
assert archive['archive']['operationId'] == original
assert archive['archive'] == adopt['archive'] == cold['archive']
rejected=read('rejected-original-root-read')
assert rejected['handoff']['state']=='NOT_RECORDED' and rejected['ids']['handoffId']==refused
assert rejected['publication']['state']==rejected['start']['state']=='NOT_FOUND'
assert rejected['senderRecords']==0
proof=read('root-archive-reference')
mark=read('gwt-adopted-marker')
assert mark['archiveId']==proof['archive']['archiveId']==archive['archive']['archiveId']
assert mark['sourceRef']['operationId']==original
assert mark['continuationAllowed'] is False
assert archive['archive']['state'] == 'ARCHIVE_RECORDED'
assert read('native-full-projection') == {'projectedHandoff': refused, 'result': {'error': 'CAPACITY'}}

before, released, after = (read(name) for name in (
    'native-full', 'native-slot-released', 'native-after-reissue-attempt'))
assert [phase['summedActive'] for phase in (before, released, after)] == [32, 31, 31]
assert len(before['handoffs']) == len(before['retired']) == 32
assert refused not in after['handoffs']
assert sorted(before['handoffs']) == sorted(row['handoffId'] for row in records)
assert {row['action'] for row in before['operations'].values()} == {'generation-prepare', 'generation-backup-verify'}
for key in ('handoffs', 'retired', 'requests', 'main', 'root', 'boot', 'source', 'operations',
            'leaseInode', 'agentInvocation'):
    assert before[key] == released[key] == after[key]
assert before['archiveKeys'] == []
assert released['archiveKeys'] == after['archiveKeys'] == [['handoffs', original]]
assert not cold['requests']
codes = dict(row.split() for row in (BASE / 'exit-codes.tsv').read_text().splitlines())
for step in ('install', 'browser-fill-resume', 'native-capacity-fence', 'archive-releases-one-native-slot',
             'browser-adopt-local-resolved', 'browser-retained-original', 'original-sender-read',
             'installed-payload'):
    assert codes[step] == '0', step
for step in ('browser-readmit', 'browser-readmit-final'):
    assert codes[step] == '1', step
payloads = [line.split('\t') for line in (BASE / 'installed-payload.tsv').read_text().splitlines()
            if line.startswith('PAYLOAD\t')]
assert len(payloads) == len({row[3] for row in payloads}) == 273
assert {row[1] for row in payloads} == {'core', 'networking', 'gwt', 'deployment', 'wires', 'cloud', 'agent'}
print('R190 verified: 32 retained grants, one archive frees one slot, both readmissions unresolved; 273 payloads')
