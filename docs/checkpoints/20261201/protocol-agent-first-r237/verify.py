"""Check retained synthetic fixture receipts without contacting a gateway."""
import json
from pathlib import Path
import sys
import uuid

root = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path(__file__).resolve().parent


def read(name):
    return (root/name).read_text()


def read_json(name):
    return json.loads(read(name))


def indexed(name, format):
    rows = [format(line) for line in read(name).splitlines()]
    items = {row[0]: row[1:] for row in rows}
    assert len(items) == len(rows)
    return items


def browser(name):
    rows = [json.loads(line) for line in read(name).splitlines()]
    indexed_rows = {row['id']: (row['operation'],row['state'],row['resultSha256']) for row in rows}
    assert len(indexed_rows) == len(rows)
    assert all(row[1] == 'SUCCEEDED' for row in indexed_rows.values())
    return indexed_rows


phases = ('before','mixed-complete','final')
baseline, mixed, final = (
    indexed(f'{phase}-task-rows.txt', lambda line: line.split('|')) for phase in phases
)
assert tuple(map(len,(baseline,mixed,final))) == (1,3,4)
assert baseline.items() <= mixed.items() <= final.items()
assert all(entry[0] == 'SUCCEEDED' and entry[2]=='1' for entry in final.values())

baseline_read = browser('baseline-current-tasks.jsonl')
mixed_read = browser('mixed-originals.jsonl')
mixed_new = browser('mixed-current-tasks.jsonl')
final_read = browser('current-originals.jsonl')
final_new = browser('current-current-tasks.jsonl')
assert baseline_read == mixed_read
assert final_read == mixed_read | mixed_new
assert baseline.keys() == baseline_read.keys()
assert mixed.keys() == final_read.keys()
assert final.keys() == (final_read | final_new).keys()
dispatch = [json.loads(line) for line in read('mixed-dispatch.jsonl').splitlines()]
assert {row['operation'] for row in dispatch} == {'agent.status','kura.snapshot.list'}
assert {row['id'] for row in dispatch} == mixed_new.keys()
assert all(row['accepted']==202 for row in dispatch)
assert all(str(row[0])==final[identity][1] for identity,row in (final_read | final_new).items())
envelopes = indexed('encrypted-envelopes.log', lambda row: row.split('|'))
assert envelopes.keys() == final.keys()
assert all(row[:2]==['t','t'] and min(map(int,row[2:])) > 0 for row in envelopes.values())

record = [read(f'{phase}-registration.txt').strip().split('|') for phase in phases]
assert all(row[:3] == record[0][:3] for row in record)
assert record[0][0:2] == ['yofc-r237-gw','1']
epochs = [str(uuid.UUID(row[3])) for row in record]
assert len(set(epochs)) == 3
for identity in ('db-key-check','center-state'):
    assert len({read(f'{phase}-{identity}.txt') for phase in phases}) == 1

for left,right in (
    ('original-processes-before','original-processes-after-agent'),
    ('pg-before-center','pg-after-center'),
    ('gateway-before-center','gateway-after-center'),
    ('identity-in','identity-out'),
):
    assert read(left+'.txt') == read(right+'.txt')

agent_id = read('agent-maintenance-id').strip()
assert read_json('agent-staged-state.json')['requestId'] == agent_id
assert read_json('agent-staged-state.json')['state'] == 'UNKNOWN'
assert read_json('agent-published-state.json')['requestId'] == agent_id
assert read_json('agent-published-state.json')['state'] == 'APPLIED'
center_id = read('center-maintenance-id').strip()
assert read_json('center-frozen.json')['operationId'] == center_id
assert read_json('center-frozen.json')['phase'] == 'FROZEN'
assert read_json('center-maintenance-complete.json')['operationId'] == center_id
assert read_json('center-maintenance-complete.json')['state'] == 'APPLIED'
assert read_json('fenced-ready.json')['protocolMajor'] == 1
assert read('new-agent-elf.sha256').strip() in read('final-agent-state.txt')
assert read('before-db-key-check.txt').strip()
print('R237 1→3→4 original encrypted task rows, browser results, three mTLS epochs and stable binding verified')
print('The original center and PG stayed live during Agent maintenance. The new Agent, Main and PG stayed live during center maintenance.')
