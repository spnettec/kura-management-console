from pathlib import Path
import json
import re
import sys
r=Path(sys.argv[1])
e=r/'evidence'
job=int((e/'job').read_text())
rows=[]
for line in (e/'install-wire-final.log').read_text().splitlines():
    topic,payload=line.split('\t',1)
    rows.append((topic,json.loads(payload)['metrics']))
ack=[m for t,m in rows if '/REPLY/' in t]
notifications=[m for t,m in rows if t=='EDC/r212-account/r212-requester/DEPLOY-V2/NOTIFY/r212-gateway/install']
assert len(ack)==1 and ack[0]['response.code']==200
assert len(notifications)==1 and notifications[0]['dp.install.status']=='COMPLETED'
assert notifications[0]['job.id']==job
log=(e/'broker-complete.log').read_text().splitlines()
assert sum('Received PUBLISH' in row and '/EXEC/install' in row for row in log)==1
assert sum('Sending PUBLISH' in row and '/NOTIFY/r212-gateway/install' in row for row in log)==1
assert any('Client r212-gateway negotiated TLSv1.3' in row for row in log)
regex=r'negotiated TLS|Received PUBLISH.*(/EXEC/install|/GET/install/result|/NOTIFY/.*install)|Sending PUBLISH.*(/NOTIFY/.*install)'
(e/'broker-terminal.log').write_text(''.join(row+'\n' for row in log if re.search(regex,row)))
print(f'Original job {job}: update request once, terminal COMPLETED received once.')
