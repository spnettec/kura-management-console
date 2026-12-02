from pathlib import Path
import json
from uuid import UUID

root = Path(__file__).resolve().parent
def read(name):
    return (root / name).read_text()
def get(name):
    return json.loads(read(name))
def rows(name):
    return {line.split('|', 1)[0]: line for line in read(name).splitlines()}

pre = rows('before-task-rows.txt')
post = rows('after-task-rows.txt')
assert len(pre) == 3 and len(post) == 5 and all(post[key] == row for key, row in pre.items())
assert all(line.split('|')[1] == 'SUCCEEDED' for line in post.values())
for phase in ('before', 'after'):
    assert all(line.split('|')[3] == '1' for line in rows(phase + '-task-rows.txt').values())
    assert len(rows(phase + '-registration.txt')) == 1
old = read('before-registration.txt').strip().split('|')
new = read('after-registration.txt').strip().split('|')
assert old[:3] == new[:3] and UUID(old[3]) != UUID(new[3])
assert read('before-db-key-check.txt') == read('after-db-key-check.txt')
assert read('before-center-state.txt') == read('after-center-state.txt')
assert read('before-agent-state.txt').splitlines()[:3] == read('after-agent-state.txt').splitlines()[:3]
for phase in ('bound', 'maintenance-off', 'after-online'):
    event = get(phase + '-center.json')
    assert [event['id'],str(event['bindingGeneration']),event['certificateSha256']] == old[:3]
    assert event['online'] is (phase != 'maintenance-off')
    if phase != 'maintenance-off':
        assert event['kuraAvailable'] is True
originals = [json.loads(line) for line in read('mixed-originals.jsonl').splitlines()]
new_tasks = [json.loads(line) for line in read('mixed-current-tasks.jsonl').splitlines()]
assert {task['id'] for task in originals} == pre.keys()
assert {task['id'] for task in new_tasks} == post.keys() - pre.keys()
assert get('browser-stopped.json')['operationId'] == get('final-r017.log')['operationId']
print(json.dumps(dict(gateway=old[0],bindingGeneration=int(old[1]),certificateSha256=old[2],
                      oldConnectionEpoch=old[3],newConnectionEpoch=new[3],
                      originalTaskCount=len(pre),newTaskCount=len(new_tasks),
                      maintenanceId=get('browser-stopped.json')['operationId'],
                      companionId=get('continuity.json')['companionId']),indent=2))
review = get('continuity.json')
prepared = read('companion-prepare.log')
completed = read('companion-complete.log')
assert '"executionStates": {"SUCCEEDED": 3}' in prepared
assert 'premature_complete_exit=1' in read('companion-incomplete.log')
for log, state in [(prepared, 'UNKNOWN'), (completed, 'APPLIED')]:
    events = [json.loads(line) for line in log.splitlines() if line.startswith('{')]
    assert any(event.get('requestId') == review['companionId'] and event['state'] == state for event in events)
readiness = [json.loads(line) for line in completed.splitlines() if line.startswith('{') and 'READY' in line]
assert len(readiness) == 3 and all(item['currentReadiness'] == 'READY' and not item['remoteEnabled'] for item in readiness)
receipt = get('r017-receipt.json')
assert receipt['operationId'] == review['maintenanceId']
assert receipt['stopReceipt']['returnCode'] == receipt['activationReceipt']['returnCode'] == 0
assert sum(line.startswith('PAYLOAD\t') for line in read('installed-payload.log').splitlines()) == 273
assert 'Wires contains zero provider copies.' in read('handoff.log')
codes = dict(line.split('\t') for line in read('exit-codes.tsv').splitlines())
assert {key for key, code in codes.items() if code == '1'} == {'enroll-precheck','cockpit-activate','continuity-uuid-check'}
assert all(code in {'0','1'} for code in codes.values())
assert read('park.log').count('exited 0') == 3
