"""Verify the retained public stage, binding, runtime observations and task receipts."""
from pathlib import Path
import json
import re
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[2] / 'e2e-scripts-20261126'))
from enrollment_evidence import verify_enrollment

def data(path):
    return json.loads(path.read_text())

gw = 'yofc-r158-gw'
public = here/'public'
work = public/'gw'/gw
checked = data(work/'enrollment.json')
request, spki, cert = verify_enrollment(work, gw, public/'pki/client-ca.pem', checked['verifiedAt'], require_stage=True)
assert checked['requestId'] == request and checked['spkiSha256'] == spki and checked['certificateSha256'] == cert
assert (work/'bind.txt').read_bytes() == (here/'read-bind.txt').read_bytes()
states = here/'states'
for phase, online, available in [('bound',False,None),('enable',True,True),('disable',False,None),
                                 ('reconnect',True,True),('agent-restart',True,True),('center-restart',True,True),
                                 ('main-down',True,False),('main-restored',True,True)]:
    record = data(states/(phase+'-center.json'))
    assert record['id'] == gw and record['bindingGeneration'] == 1 and record['certificateSha256'] == cert
    assert record['online'] is online and (available is None or record['kuraAvailable'] is available), phase
def process(phase):
    text = (states/(phase+'-services.txt')).read_text()
    match = re.search(r'AgentPID=(\d+) MainPID=(\d+)', text)
    invocation = re.search(r'^AgentInvocation=(\w+)$', text, re.M).group(1)
    assert re.search(r'CapEff:\s*0+\s*$',text,re.M) and re.search(r'NoNewPrivs:\s*1\s*$',text,re.M)
    return (*match.groups(), invocation)
assert len({process(phase) for phase in ('bound','enable','disable','reconnect')}) == 1
a, j, invocation = process('reconnect')
a2, j2, invocation2 = process('agent-restart')
assert a != a2 and j == j2 and invocation != invocation2
assert process('agent-restart') == process('center-restart')
a3, j3, invocation3 = process('main-restored')
assert (a2, invocation2) == (a3, invocation3) and j3 != j2
tasks = here/'tasks'
rows = [line.split('\t') for line in (tasks/'tasks-db.tsv').read_text().splitlines()]
assert sorted(int(row[2]) for row in rows) == [1,3,4]
receipts = [json.loads(line) for f in tasks.glob('*.jsonl') for line in f.read_text().splitlines()]
for task, gateway, operation, status, generation, epoch in rows:
    assert gateway == gw and status == 'SUCCEEDED' and generation == '1' and epoch
    records = [row for row in receipts if row['id'] == task and row['gateway'] == gateway]
    assert len(records) == 2 and records[0]['httpStatus'] == 202
    assert records[1]['state'] == status and records[1]['operation'] == int(operation)
print('verified original stage and binding, eight center states, process continuity and three PostgreSQL task receipts')
