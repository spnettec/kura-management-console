import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def text(filename):
    return (ROOT/filename).read_text()


def load(name):
    return json.loads(text(name+'.json'))


def trace(filename):
    return [line.split('\t') for line in text(filename).splitlines()]


old=load('incident-original')
old_rows=trace('original-preparation-dispatches.tsv')
assert old['preflightReason']=='PREPARATION_PENDING'
assert old['observed']['prepared']['id']==old_rows[0][1]
assert old['observed']['prepared']['nativeState']=='SUCCEEDED'
assert old['observed']['blocked']['id']==old_rows[1][1]
assert old['observed']['blocked']['senderState']=='INTAKE'
assert old['observed']['blocked']['nativeState'] is None
assert old_rows[1][3]=='UNKNOWN'
assert 'FAILED (failures=2)' in text('unit-baseline.log')
assert 'Ran 71 tests' in text('unit-candidate.log') and text('unit-candidate.log').endswith('OK\n')
assert all('BUILD SUCCESS' in text(step+'-summary.txt') for step in ('build-support','core-reactor','core-deb'))
assert len(text('installed-payload.tsv').splitlines())==274

rows=trace('preparation-dispatches.tsv')
assert [row[0] for row in rows]==['1','2','3']
assert all(row[2]=='200' for row in rows)
assert [row[3] for row in rows]==['SUCCEEDED,ROOT_ORIGINAL','NOT_DISPATCHED,SERVER_NO_DISPATCH','SUCCEEDED,ROOT_ORIGINAL']
first,refused,following=[row[1] for row in rows]
assert len({first,refused,following,old_rows[0][1],old_rows[1][1]})==5
before,warm,cold=[load(phase+'-native') for phase in ('refusal','warm','cold')]
assert old['root']!=before['root']
assert before['firstState']=='PREPARED' and warm['firstState']==cold['firstState']=='CANCELLED'
assert before['first']['id']==first
assert warm['first']==cold['first']==before['first']
assert warm['refused']==cold['refused']==before['refused']
assert before['refused']['id']==refused and before['refused']['state']=='NOT_ADMITTED'
assert not before['refused']['native']
assert warm['next']['id']==following and cold['next']==warm['next']
assert warm['archiveKeys']==cold['archiveKeys']==[['operations',first]]
assert warm['main']!=cold['main']
assert {key:value for key,value in warm.items() if key!='main'}=={
    key:value for key,value in cold.items() if key!='main'
}
for key in ('root','boot','lease','agentInvocation','source'):
    assert before[key]==cold[key]
dispatch,cancel=[json.loads(row) for row in text('cancel-original.jsonl').splitlines()]
assert dispatch['request']['preparationId']==first
assert dispatch['request']['operationId']==cancel['result']['operationId']==warm['cancellation']['id']
assert cancel['result']['state']=='SUCCEEDED' and cancel['result']['historyRetained']
assert not cancel['result']['credentialsChanged']
for phase in ('seed','refuse','readmit','archive','cold'):
    assert load('browser-'+phase)['pass']
browser=load('browser-cold')
assert browser['refusedOriginal']==['NOT_DISPATCHED','SERVER_NO_DISPATCH']
assert browser['originalArchive']==load('browser-archive')['archive']
assert browser[following]==['SUCCEEDED','ROOT_ORIGINAL']
assert not set(browser['calls']) & {'prepareGeneration','verifyGenerationBackup','createHandoff','closeAdmission','archiveRecord'}
assert text('preserved-after.txt')==text('preserved-before.txt')+'r190_root=246:12555351\n'
assert text('r21-before.txt')==text('r21-after.txt')
assert 'exited 0 false' in text('park.log') and 'exited 0 false' in text('original-park.log')
print('R197 verified: original intake preserved, fresh refusal, cancellation, readmission and cold receipts')
