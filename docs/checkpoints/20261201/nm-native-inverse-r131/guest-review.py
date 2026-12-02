import hashlib
import json
from pathlib import Path
import subprocess

case=Path('/srv/yofc-r130')
root=Path('/var/lib/kura-management-nm-writer')
parent=json.loads((case/'prepare.raw').read_text())['result']
op=(case/'operation.id').read_text().strip()
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert parent['operationId']==op
assert (root.stat().st_dev,root.stat().st_ino)==(2050,2884298)
base=['/usr/sbin/runuser','--user','root','--group','kura-management','--',
      '/usr/bin/yofc-management-agent','native-nm-startup']
def call(phase, token=parent['confirmationToken'], operation=op):
    return subprocess.run(base+[operation,phase],input=json.dumps({'confirmationToken':token}),text=True,capture_output=True,timeout=70)
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
protected=[root/'nm-ownership/retirement.json',root/'nm-ownership/transaction.json',root/'firewall/imported-confirmed.json',
    root/'nm/nat-confirmed.json',root/'nm-ownership'/f'{op}.lease.json',root/'firewall/boot-restore'/f'{boot}.receipt.json']
def snapshot():
    return [(p.stat().st_dev,p.stat().st_ino,digest(p)) for p in protected]
before=snapshot()
expected=(case/'evidence/retirement-decision.json').read_text()
assert call('retirement-original').stdout==expected
for label, reply in [('wrong token',call('retired-inverse-review','0'*32)),('wrong ID',call('retired-inverse-review',operation='d3bffc8f-6d68-499b-b29e-ab9958fb1356'))]:
    assert reply.returncode==1 and not reply.stdout and 'FORBIDDEN' in reply.stderr,(label,reply.stderr)
    print(label,'FORBIDDEN',flush=True)
result=call('retired-inverse-review')
assert result.returncode==0,result.stderr
v=json.loads(result.stdout)
assert v['operationId']==op and v['state']=='RETIRED_INVERSE_REVIEWED' and v['retirementSha256']==before[0][2]
assert not v['kernelEffect'] and not v['writeEnabled'] and v['physicalEpoch']['bootId']==boot
receipt=json.loads(protected[-1].read_text())['nativeReadback']
assert receipt['kernelGeneration']==v['expectedGeneration']
assert v['ruleAndPolicyCommands']==120 and v['wireBytes']>120
assert call('retired-inverse-review').stdout==result.stdout and call('retirement-original').stdout==expected
assert snapshot()==before
print(json.dumps(v,sort_keys=True))
