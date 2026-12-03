"""Send one named fixture request, with the receiver logging inside its own container."""
from pathlib import Path
import json
import subprocess
import sys
import time

scene, phase, expected = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
evidence=scene/'evidence'
request=json.loads((scene/'private/broker-files/requests'/f'{phase}.json').read_text())['metrics']
id=request['request.id']
job=request['job.id']
broker=(evidence/'broker-id').read_text().strip()
d=['docker','--context','orbstack']
assert subprocess.check_output(d+['inspect','-f','{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}}',broker], text=True).strip()=='running r212-system-update-result'
g=d+['exec',broker]
subprocess.run(d+['exec','-d',broker,'sh','-ec',
                    'set -C; exec sh /r212/client.sh subscribe "$1" > "/r212/$1.received" 2>"/r212/$1.sub-error"',
                    'sh',phase],check=True)
for _ in range(50):
    logs=subprocess.run(d+['logs',broker],capture_output=True,text=True,check=True)
    ack=[line for line in (logs.stdout+logs.stderr).splitlines() if f'Sending SUBACK to r212-sub-{phase}-{id}' in line]
    if ack:
        (evidence/f'{phase}-suback.log').write_text('\n'.join(ack)+'\n')
        break
    time.sleep(.2)
else:
    raise SystemExit('Broker subscription was not accepted')
(evidence/f'{phase}-dispatch').open('x').close()
subprocess.run(g+['sh','/r212/client.sh','publish',phase],check=True)

def observe():
    actual=subprocess.check_output(g+['cat',f'/r212/{phase}.received'],text=True)
    target=evidence/f'{phase}-wire.log'
    target.write_text(actual)
    return [(topic,json.loads(payload)['metrics']) for line in actual.splitlines() if '\t' in line
            for topic,payload in [line.split('\t',1)]]
prefix='EDC/r212-account/r212-requester/DEPLOY-V2/'
for _ in range(75):
    rows=observe()
    ack=[r for t,r in rows if t==prefix+'REPLY/'+id]
    if ack:
        assert len(ack)==1 and ack[0]['response.code']==200, ack
        if expected=='ACK':
            break
        downloads=[r for t,r in rows if t==prefix+'NOTIFY/r212-gateway/download'
                   and r.get('job.id')==job and r.get('dp.download.status')==expected]
        if len(downloads)==2:
            break
    time.sleep(.3)
else:
    raise SystemExit('Missing expected original messages')
print((evidence/f'{phase}-wire.log').read_text(),end='')
