from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent


def text(name):
    return (ROOT/name).read_text()


def read(name):
    return json.loads(text(name+'.json'))


def lines(name):
    return [json.loads(line) for line in text(name+'.jsonl').splitlines()]


fill=lines('backfill-root')
original=[row for row in fill if row['step']=='closed']
planned=[row for row in fill if row['step']=='begin-reservation']
assert [row['number'] for row in original]==list(range(1,257))
assert [row['number'] for row in planned]==list(range(1,258))
assert len({row['admissionId'] for row in planned})==len({row['operationId'] for row in planned})==257
for begin,closed in zip(planned,original):
    assert begin['operationId']==closed['operationId'] and begin['admissionId']==closed['admissionId']
    assert closed['state']=='NOT_ADMITTED'
assert fill[-1]['step']=='capacity-control' and fill[-1]['response']=={'error':'CAPACITY','schema':1}
assert planned[-1]['admissionId']==fill[-1]['admissionId']

full,archived,probe,cold=(read(phase+'-native') for phase in ('saturated','archived','probe','cold'))
states=(full,archived,probe,cold)
assert len(full['gwtFixtures'])==64 and read('gwt-fixture')['modeledMetadata']
assert all(row['gwtActiveNoDispatch']==64 and row['nativeOperations']==0 for row in states)
assert [row['rootActive'] for row in states]==[256,255,256,256]
assert [row['rootPhysical'] for row in states]==[256,256,257,257]
assert set(full['originalRoot'])=={row['admissionId'] for row in original}
for field in ('root','dataRoot','boot','lease','agentInvocation','credentials','anchor','gwtFixtures','old','originalRoot'):
    assert all(row[field]==full[field] for row in states[1:])
assert full['old']['state']=='ORIGINAL_ROOT_RESERVATION_ABSENT'
assert not full['old']['nativeOperation']
assert full['archiveKeys']==[]
assert archived['archiveKeys']==probe['archiveKeys']==cold['archiveKeys']==[['sender-admissions',original[0]['admissionId']]]
assert full['probe'] is None and archived['probe'] is None
assert probe['probe']['kind']=='GENERATION' and probe['probe']['state']=='NOT_ADMITTED'
assert not probe['probe']['nativeOperation']
assert probe['probe']['id']!=full['old']['id']
assert probe['main']!=cold['main']
assert {key:val for key,val in probe.items() if key!='main'}=={key:val for key,val in cold.items() if key!='main'}

receipt=lines('root-archive')[-1]['receipt']
assert receipt==read('root-archive-cold')
assert receipt['state']=='ARCHIVE_RECORDED' and receipt['originalsRetained']
assert receipt['entries'][0]['operationId']==original[0]['admissionId']
authority=read('original-authority-cold')
assert authority['old']['state']=='UNRESOLVED' and authority['old']['admissionId']==full['old']['admission']
assert authority['probe']['state']=='NOT_ADMITTED' and authority['probe']['admissionId']==probe['probe']['admission']

assert read('limit-dispatch')['tags']==['UNKNOWN']
assert read('limit-dispatch')['id']==full['old']['id']
assert read('probe-dispatch')['tags']==['NOT_ADMITTED','ROOT_ADMISSION_CLOSED','ORIGINAL_ADMISSION_CLOSED']
assert read('probe-dispatch')['id']==probe['probe']['id']
for phase in ('seed','read-original','probe','cold'):
    assert read('browser-'+phase)['pass']
browser=read('browser-cold')
assert browser['readOriginal']=={'id':full['old']['id'],'state':'UNKNOWN'}
assert browser['readProbe']=={'id':probe['probe']['id'],'state':'NOT_ADMITTED'}
assert browser['closureAvailable'] is False
assert not {item['method'] for item in browser['mutations']} & {
    'createBackup','restoreBackup','prepareGeneration','closeAdmission','archiveRecord'}

assert len(text('installed-payload.tsv').splitlines())==274
assert len({line.split('\t')[0] for line in text('api2-installed.tsv').splitlines()})==1
assert text('preserved-after.txt')==text('preserved-before.txt')+'r190_root=246:12555351\n'
assert text('r21-before.txt')==text('r21-after.txt')
assert 'exited 0 false r199-dual-history-capacity' in text('park.log')
print('R199 verified: dual saturation, signed capacity release, preserved original and independent cold refusal')
