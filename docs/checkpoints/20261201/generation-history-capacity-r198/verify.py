from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def text(filename):
    return (ROOT/filename).read_text()


def load(stem):
    return json.loads(text(stem+'.json'))


def rows(filename):
    return [line.split('\t') for line in text(filename).splitlines()]


trace=rows('preparation-dispatches.tsv')
assert [int(line[0]) for line in trace]==list(range(1,67))
ids=[line[1] for line in trace]
assert len(ids)==len(set(ids))==66
assert all(line[2]=='200' for line in trace)
assert all(line[3]=='SUCCEEDED,ROOT_ORIGINAL' for line in trace[:64]+trace[65:])
assert trace[64][3]=='UNKNOWN'

cancel=[json.loads(line) for line in text('cancellations.jsonl').splitlines()]
assert [item['index'] for item in cancel]==list(range(1,65))+[66]
assert [item['request']['preparationId'] for item in cancel]==ids[:64]+ids[65:]
assert all(item['request']['preparationId']==item['result']['preparationId']
           and item['request']['operationId']==item['result']['operationId']
           and item['result']['state']=='SUCCEEDED'
           and item['result']['historyRetained'] and not item['result']['credentialsChanged']
           for item in cancel)
assert len({item['request']['operationId'] for item in cancel})==65

before,limit,closed,archived,next_,cold=(load(label+'-native') for label in
    ('full','limit','closed','archived','readmitted','cold'))
all_states=(before,limit,closed,archived,next_,cold)
assert [stage['gwtActive'] for stage in all_states]==[64,64,64,63,64,64]
assert [stage['physicalPrepared'] for stage in all_states]==[64,64,64,64,65,65]
assert [stage['rootPhysicalOperations'] for stage in all_states]==[128,128,128,128,130,130]
assert [stage['rootActiveOperations'] for stage in all_states]==[128,128,128,127,129,129]
assert set(before['prepared'])==set(ids[:64])
assert before['prepared']==limit['prepared']==closed['prepared']==archived['prepared']
assert before['prepared']=={key:val for key,val in next_['prepared'].items() if key!=ids[65]}
assert set(next_['prepared'])==set(ids[:64]+ids[65:])
assert before['refused'] is None
assert limit['refused']['state']=='RESERVED'
assert closed['refused']['state']=='NOT_ADMITTED'
assert closed['refused']==archived['refused']==next_['refused']==cold['refused']
for state in all_states[1:]:
    assert state['refused']['operationId']==ids[64]
    assert state['refused']['admissionId']==limit['refused']['admissionId']
    assert not state['refused']['hasNativeRecord']
assert archived['archivedOperations']==[ids[0]]
assert archived['archivedOperations']==next_['archivedOperations']==cold['archivedOperations']
for name in ('root','dataRoot','boot','leaseInode','agentInvocation','source'):
    assert all(stage[name]==before[name] for stage in all_states[1:])
assert next_['main']!=cold['main']
assert {key:val for key,val in next_.items() if key!='main'}=={key:val for key,val in cold.items() if key!='main'}

for phase in ('seed-relay','fill','limit','close','archive','readmit','cold'):
    assert load('browser-'+phase)['pass']
assert load('browser-limit')['limit']==ids[64]
assert load('browser-close')['closedReservation']==ids[64]
assert load('browser-close')['closedOriginalResult']==['NOT_DISPATCHED','SERVER_NO_DISPATCH']
assert load('browser-archive')['archive']['id']==ids[0]
assert load('browser-cold')['originalArchive']==load('browser-archive')['archive']
assert load('browser-cold')['closedOriginalResult']==['NOT_DISPATCHED','SERVER_NO_DISPATCH']
assert not set(load('browser-cold')['calls']) & {'prepareGeneration','verifyGenerationBackup',
                                               'createHandoff','closeAdmission','archiveRecord'}
assert len(rows('installed-payload.tsv'))==274
assert len(rows('api2-installed.tsv'))==2
assert len({line[0] for line in rows('api2-installed.tsv')})==1
assert text('preserved-after.txt')==text('preserved-before.txt')+'r190_root=246:12555351\n'
assert text('r21-before.txt')==text('r21-after.txt')
assert 'exited 0 false r198-generation-history' in text('park.log')
print('R198 verified: real 64-generation quota, original closure, signed archive, readmission and cold continuity')
