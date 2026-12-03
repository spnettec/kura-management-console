"""Verify R189 original-identity and no-restart receipts offline."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + '.json')).read_text())


r21=read('r21-original')
assert r21['root']=='96:257' and r21['boot']=='f7c94e53-d6a3-4405-82fc-0a2c9cf187db'
assert r21['main']==0 and r21['limits']['noNewPrivs']==1
assert all(int(cap,16)==0 for cap in r21['limits']['capabilities'].values())
assert r21['originalSourceKeyMatches'] and r21['originalSourceProvisioningMatches']
assert r21['originalPublication']['operationId']=='d34bb14f-521c-469c-afde-1a0f2396ffd9'
assert r21['originalPublication']['state']=='UNKNOWN' and not r21['originalPublication']['startupAuthorized']
assert r21['originalStart']['state']=='NOT_FOUND'
assert 'ordinary-record-preflight Unresolved key operation' in (HERE/'r21-package-gate.txt').read_text()

stopped, unknown, complete=(read(n) for n in ('stopped-original','unknown-start','completed-original'))
op=stopped['operationId']
assert stopped['stopReceipt']['exitCode']==0 and not stopped['stopReceipt']['forcedSignalIssued']
assert [r['phase'] for r in (stopped,unknown,complete)]==['STOPPED','UNKNOWN','COMPLETE']
assert unknown['operationId']==complete['operationId']==op
assert set(unknown['stageIntents'])=={'freeze','stop','upgrade'}
assert set(complete['stageIntents'])==set(unknown['stageIntents'])|{'verify-start'}
assert unknown['receipts']['start-generation']==complete['receipts']['start-generation']=={'commandReturnedSuccess':True}
assert set(unknown['intents'])==set(unknown['receipts'])
assert set(complete['intents'])-set(unknown['intents'])=={'complete','enable-restart'}
assert 'complete' not in unknown['intents']
assert complete['priorStartReview']['existingStartReceiptRequired'] and not complete['priorStartReview']['newStartIssued']
assert 'fencedStartupVerified' not in unknown and complete['fencedStartupVerified']['originalFenceStillPresent']
assert unknown['newGeneration']['containerId']==complete['newGeneration']['containerId']
assert complete['completionReceipt']['operationId']==op and complete['completionReceipt']['state']=='APPLIED'
assert read('active-fence-before')['active']['operationId']==op and read('active-fence-after')['active'] is None
assert read('candidate-inside-health')['status']=='ready'
for stage in ('stop-original','upgrade-under-fault','verify-original-start'):
    browser=read('ui-'+stage)
    assert browser['pass'] and browser['maintenanceOperationId']==op

before=(HERE/'runtime-before-original-verification.txt').read_text().split()
after=(HERE/'runtime-after-original-verification.txt').read_text().split()
assert before[:4]==after[:4] and before[3]=='true' and before[-1]=='no' and after[-1]=='unless-stopped'
assert len({line.split()[0] for line in (HERE/'r21-readback-sha256.txt').read_text().splitlines()})==1
assert 'originalStartRecord={"commandReturnedSuccess":true}' in (HERE/'event-retention.txt').read_text()
assert (HERE/'filter-before.txt').read_bytes()==(HERE/'filter-restored.txt').read_bytes()
capture=lambda stage:(HERE/f'capture-{stage}.txt').read_text().splitlines()[2:]
assert capture('before')==capture('after')
assert 'HTTPS READY 1' in capture('after') and 'original administrator login HTTP 200' in capture('after')
codes=dict(line.split() for line in (HERE/'exit-codes.tsv').read_text().splitlines())
assert all(codes[stage]=='0' for stage in ('read-original-fence','read-package-record-gate','arm-fixture-ready-probe-fault',
                                           'disarm-fixture-ready-probe-fault','verify-original-process-without-restart',
                                           'capture-after','park-fixture'))
print('R189 receipts verified')
