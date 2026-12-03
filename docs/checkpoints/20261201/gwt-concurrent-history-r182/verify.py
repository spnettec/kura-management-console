from pathlib import Path
from collections import Counter
import json
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
def text(path):
    return (root / path).read_text()

def data(path):
    return json.loads(text(path))

dispatches = [line.split('\t') for line in text('operations.tsv').splitlines()]
ids = {row[1] for row in dispatches}
assert len(dispatches) == len(ids) == 64
assert all(row[2] == 'ROOT_ORIGINAL_SUCCEEDED' for row in dispatches)
catalog = sorted(kind + ':' + id for kind in ('ADMISSION', 'LEGACY') for id in ids)
archive = data('browser-archive-concurrent-seed-1.json')
assert archive['pass'] and len(archive['archiveId']) == 36
first = dispatches[0][1]
results = {}
for phase in ('warm', 'cold'):
    before = data(f'native-fixed-{phase}-before.json')
    after = data(f'native-fixed-{phase}-after.json')
    assert before == after
    assert set(before['originalFileSets']) == set(before['localIds']) == set(before['rootIds']) == ids
    read = data(f'concurrent-fixed-{phase}.json')
    assert read['pass'] and not read['mutations']
    assert list(sum(read['pages'], [])) == catalog
    assert [len(page) for page in read['pages']] == [20] * 6 + [8]
    expected_methods = {'listArchives': 7, 'getArchive': 7, 'getOperation': 7}
    assert dict(Counter(event['method'] for event in read['reads'])) == expected_methods
    assert len(read['activity']) == 3 and all(row['ok'] and row['method'] == 'listAdmissions' for row in read['activity'])
    assert len(read['originalQueries']) == len(read['archiveQueries']) == 7
    assert all(item['correct'] and item['id'] in ids for item in read['originalQueries'])
    assert all(item['correct'] and item['id'] == first and item['archiveId'] == archive['archiveId']
               for item in read['archiveQueries'])
    assert all(event['http'] == 200 and event['end'] >= event['start'] for event in read['reads'])
    intervals = read['reads']
    cross = [frozenset({left['method'], right['method']})
             for i, left in enumerate(intervals) for right in intervals[i+1:]
             if left['role'] != right['role'] and left['start'] < right['end'] and right['start'] < left['end']]
    assert {'listArchives', 'getArchive'} in cross and {'listArchives', 'getOperation'} in cross
    results[phase] = {'readCount': len(intervals), 'overlaps': len(cross),
                      'reservationLists': len(read['activity']),
                      'maximumRpcMs': round(max(item['end'] - item['start'] for item in intervals), 1)}
warm = data('native-fixed-warm-before.json')
cold = data('native-fixed-cold-before.json')
for name in ('root','boot','machineSha256','first','originalFileSets','originalFiles','archives','localIds','rootIds'):
    assert data('native-warm-before.json')[name] == warm[name] == cold[name]
assert warm['main'] != cold['main']
assert text('bus-before') != text('bus-after')
original = data('concurrent-diagnostic.json')
assert not original.get('pass') and original['mutations'] == []
assert len(original['activity']) == 3 and len(original['reads']) == 3
assert any('end' not in row for row in original['activity'])
assert all(event['end']-event['start'] >= 900 for event in original['reads'])
print(json.dumps({'root':warm['root'], 'physicalArchiveRecords':len(catalog), 'retainedBackups':len(ids),
                  'archiveId':archive['archiveId'], **results},indent=2))
