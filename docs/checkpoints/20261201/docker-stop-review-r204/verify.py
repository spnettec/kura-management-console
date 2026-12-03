import ast
from hashlib import sha256
import json
from pathlib import Path


root=Path(__file__).parent


def read(name):
    return (root/name).read_text()


def load(name):
    return json.loads(read(name))


baseline=load('unknown-before-running-review.json')
operation=baseline['operationId']
deployment=baseline['deploymentId']
assert baseline['phase']=='UNKNOWN' and baseline.get('stopReceipt') is None
assert read('unknown-before-running-review.json')==read('unknown-after-running-review.json')==read('unknown-after-process-exited.json')
assert baseline['stopTarget']['process']==baseline['receipts']['stop']['process']==baseline['intents']['stop']['process']
assert baseline['receipts']['stop']['signalDelivered']
assert baseline['intents']['stop']['action']=='pidfd SIGINT'
stop=load('scheduler-stopped.json')
resumed=load('scheduler-resumed.json')
assert stop['process']==resumed['process']==baseline['stopTarget']['process']
assert stop['fixtureSignal']=='SIGSTOP' and resumed['fixtureSignal']=='SIGCONT'
assert (int(resumed['pending'],16)|int(resumed['sharedPending'],16))&2
reviewed=load('reviewed-stopped-original.json')
assert reviewed['operationId']==operation and reviewed['deploymentId']==deployment
assert reviewed['phase']=='STOPPED' and reviewed.get('newGeneration') is None
assert reviewed['priorStopReview']['previousPhase']=='UNKNOWN'
assert reviewed['priorStopReview']['originalSignalReceiptRequired']
assert reviewed['priorStopReview']['newSignalIssued'] is False
assert reviewed['stopReceipt']['reviewedOriginalStop']
assert reviewed['stopReceipt']['containerStartedAt']==baseline['stopTarget']['containerStartedAt']
assert reviewed['intents']==baseline['intents'] and reviewed['receipts']==baseline['receipts']
assert set(reviewed['stageClaims'])=={'freeze','stop','verify-stop'}
assert load('old-container-state.json')['StartedAt']==baseline['stopTarget']['containerStartedAt']
assert load('old-container-state.json')['ExitCode']==0
assert load('old-container-state.json')['Pid']==0
assert read('original-exited.tsv').split()==[baseline['oldGeneration']['containerId'],'exited','0','0','false','no']

complete=load('completed-original.json')
assert complete['operationId']==operation and complete['phase']=='COMPLETE'
assert set(complete['stageIntents'])==set(complete['stageClaims'])=={'freeze','stop','verify-stop','resume'}
assert complete['stopReceipt']==reviewed['stopReceipt']
assert complete['stopTarget']==baseline['stopTarget']
assert complete['receipts']['stop']==baseline['receipts']['stop']
assert complete['intents']['stop']==baseline['intents']['stop']
assert complete['completionReceipt']['operationId']==operation and complete['completionReceipt']['state']=='APPLIED'
assert complete['fencedStartupVerified']['originalFenceStillPresent']
assert complete['newGeneration']['containerId']!=complete['oldGeneration']['containerId']
assert complete['newGeneration']['command']==['serve-maintenance',operation]
assert read('completed-original.json')==read('completed-before-park.json')==read('completed-after-park.json')
assert load('fence-before.json')==load('fence-after.json')
assert load('fence-final.json')=={'active':None}
assert load('final-installation-maintenance.json')=={'ok':True}

for phase,step in [('stop-timeout','STOP_REQUESTED'),('reject-running-review','VERIFY_STOP_REQUESTED'),('verify-stopped','STOPPED'),('resume-reviewed','COMPLETE')]:
    ui=load('ui-'+phase+'.json')
    assert ui['pass'] and ui['maintenanceOperationId']==operation and ui['deploymentId']==deployment
    assert ui['readOnlyObservationEnabled'] and ui['savedStep']==step
assert load('ui-reject-running-review.json')['rejectionMessage']
assert load('ui-verify-stopped.json')['resumeDisabled'] is False
assert load('ui-verify-stopped.json')['verifyStopDisabled']
before=read('capture-before.txt').splitlines()
after=read('capture-after.txt').splitlines()
stable=lambda rows:[row for row in rows if row.startswith(('state ','db ','console-volume '))]
assert stable(before)==stable(after)
before_process=ast.literal_eval(next(row.removeprefix('process ') for row in before if row.startswith('process ')))
after_process=ast.literal_eval(next(row.removeprefix('process ') for row in after if row.startswith('process ')))
assert before_process==baseline['stopTarget']['process']
assert before_process['pid']!=after_process['pid'] and after_process['uid']==999
assert after_process['exeSha256']==load('formal-image.json')['image']['binarySha256']
assert 'Ran 33 tests' in read('arm64-packaging-tests.log') and read('arm64-packaging-tests.log').rstrip().endswith('OK')
manifest={row['path']:row['sha256'] for row in load('source-manifest.json')['sourceFiles']}
installer=read('installed-installer-files.txt').splitlines()
assert installer[0]=='0.1.0~r204-1 all installed'
for line in installer[1:]:
    digest,path=line.split()
    source='packaging/cockpit/'+Path(path).name if '/cockpit/' in path else 'packaging/'+Path(path).name
    assert manifest[source]==digest
assert load('formal-installer.json')['sha256']==read('installer.sha256').split()[0]
assert read('installer-revision.txt')==read('fix-revision.txt')
assert read('r203-untouched-original.json')==read('r203-original-after.json')
assert load('r203-original-after.json')['phase']=='UNKNOWN'
assert 'stopTarget' not in load('r203-original-after.json')
assert read('protected-before.txt')==read('protected-after.txt')
assert read('root-before-poweroff.txt').strip() in read('scene.log').splitlines()
nested=read('nested-parked.tsv').splitlines()
assert len(nested)==3 and all(row.split()[1:]==['exited','0','0','false'] for row in nested)
assert read('outer-parked.tsv').split()==[read('id').strip(),'exited','130','0','false']
for item in ('docker','orb','parallels'):
    assert sorted(read('before-'+item).splitlines())==sorted(read('after-'+item).splitlines())
print('R204 original stop review, running refusal, same-ID resume, data and retained legacy scene passed')
