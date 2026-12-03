"""Validate retained evidence only; no gateway access, writes, VM or container starts."""
from pathlib import Path
import hashlib,io,json,re,struct,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent
read=lambda p:(root/p).read_text()
load=lambda p:json.loads(read(p))
pid=read('pid').strip();business=read('business-id').strip()
factory='org.eclipse.kura.container.provider.ContainerInstance'
creation='08fdeccf-813b-4c0b-ad31-5108fee82067'
class Binary:
    def __init__(self,data):self.source=io.BytesIO(data)
    def take(self,n):
        data=self.source.read(n);assert len(data)==n;return data
    def integer(self):return struct.unpack('>i',self.take(4))[0]
    def utf(self):return self.take(struct.unpack('>H',self.take(2))[0]).decode('ascii')
    def names(self):
        n=self.integer();assert 0<=n<=1024
        values=[self.utf() for _ in range(n)];assert len(set(values))==n
        return set(values)
    def end(self):assert self.source.read()==b''
request_bytes=(root/f'journal/client-operations/{creation}.request').read_bytes()
request=Binary(request_bytes)
assert (request.integer(),request.utf(),request.utf())==(0x4B4F5031,'op-'+creation,'plan')
assert request.integer()==1 and (request.utf(),request.utf())==(pid,factory)
assert (request.names(),request.names(),request.names())==(set(),set(),{pid});request.end()
for intent_path in sorted((root/'journal').glob('*.intent')):
    identity=intent_path.stem;intent_bytes=intent_path.read_bytes();intent=Binary(intent_bytes)
    assert intent.integer()==0x4B434931 and intent.utf()==identity
    kind=intent.utf();assert kind==('plan' if identity==creation else 'batch')
    previous=intent.utf();assert not previous or re.fullmatch('complete-[0-9a-f-]{36}',previous)
    affected=intent.names();intent.end()
    assert affected in ({pid},{'org.eclipse.kura.container.orchestration.provider.ContainerOrchestrationService'})
    complete=Binary((intent_path.with_suffix('.complete')).read_bytes())
    assert (complete.integer(),complete.utf(),complete.utf())==(0x4B434931,identity,'complete')
    assert complete.take(32)==hashlib.sha256(intent_bytes).digest();complete.end()
intent_bytes=(root/f'journal/{creation}.intent').read_bytes()
dispatch=Binary((root/f'journal/client-operations/{creation}.dispatch').read_bytes())
assert (dispatch.integer(),dispatch.utf(),dispatch.utf())==(0x4B4F5031,'op-'+creation,'dispatch')
assert dispatch.take(32)==hashlib.sha256(request_bytes).digest()
assert dispatch.take(32)==hashlib.sha256(intent_bytes).digest();dispatch.end()
for old in (root/'journal-before').rglob('*'):
    if old.is_file():assert old.read_bytes()==(root/'journal'/old.relative_to(root/'journal-before')).read_bytes()
create=load('browser-create-instance.json')
assert not create.get('pass',False)
assert len([r for r in create['requests'] if r['method']=='createFactoryComponentRecorded' and r['status']==200 and r['outcome']=='OK' and 'op-'+creation in r['operationIds']])==1
assert sum(x['action'].startswith('create-native-container-') for x in map(json.loads,read('browser-dispatch.jsonl').splitlines()))==1
for mode in ('configure-engine','enable-instance','read-fixed','read-cold','disable-only','read-disabled','reenable-only','read-reenabled'):
    report=load('browser-'+mode+'.json');assert report['pass'],mode
    if mode.startswith('read-'):assert not report['actions'] and report['enabled']==(mode!='read-disabled')
for phase in ('baseline-enabled','baseline-cold'):
    text=read('observe-'+phase+'.log')
    assert 'value=true' in text and 'descriptionImmediate=false' in text
    assert 'state=4 ' in text and 'consumers=[]' in text and 'targetServiceObjectAcquired=false' in text
for phase in ('baseline','baseline-cold'):
    assert 'curl: (7)' in read(phase+'-http.log')
    assert read(phase+'-containers.tsv')==''
for phase in ('fixed','cold','disabled','absent','reenabled'):
    text=read('observe-'+phase+'.log')
    assert 'cmCount=1' in text and 'descriptionImmediate=true' in text and 'state=8 ' in text
    assert 'consumers=[]' in text and 'targetServiceObjectAcquired=false' in text
    assert 'targetProvider=org.eclipse.kura.container.provider location=initial@reference:file:../kura/siblings/container/4s/' in text
    enabled=phase not in ('disabled','absent')
    assert 'property=container.enabled type=java.lang.Boolean value='+str(enabled).lower() in text
    http=load('http-'+phase+'.json')
    assert (http['returncode'],http['body'])==((0,'20701\n') if enabled else (7,''))
    if enabled:
        child=load('child-'+phase+'.json')
        assert child['State']['Running'] and not child['State']['OOMKilled'] and child['Name']=='/'+pid
        assert child['resources']==dict(Privileged=False,NetworkMode='host',Memory=33554432,CpuPeriod=100000,CpuQuota=25000)
        assert child['Mounts'][0]['Name']=='r207-business' and child['Mounts'][0]['Destination']=='/data'
children=[load('child-'+p+'.json') for p in ('fixed','cold','reenabled')]
assert len({x['Id'] for x in children})==3 and len({x['Image'] for x in children})==1
seed=load('volume-seed.json');baseline=load('data-baseline.json');original=baseline['files'][0]
assert original['sha256']==seed['file']['sha256'] and original['inode']==seed['file']['inode']==12974742
assert all(f.get('absent') for f in baseline['files'][1:])
first=load('data-fixed.json')
for phase,count in [('fixed',1),('cold',2),('disabled',2),('absent',2),('reenabled',3),('park',3)]:
    data=load('data-'+phase+'.json')
    assert data['volume']==seed['volume'] and data['files'][0]==original
    assert original['value']==business+'\n'
    assert [x['inode'] for x in data['files']]==[x['inode'] for x in first['files']]
    assert data['files'][1]['value']=='20701\n'
    assert data['files'][2]['value'].splitlines()==[business+' 20701']*count
    if phase in ('disabled','absent','park'):assert not data['containers']
for phase in ('cold','absent'):
    assert 'Main confirmed fully stopped' in read('restart-'+phase+'.log')
assert 'Main confirmed fully stopped' in read('baseline-restart.log')
assert 'Main confirmed fully stopped' in read('upgrade-container.log')
mains=[read('main-'+p+'.log') for p in ('baseline-cold','cold','absent')]
assert len({re.search(r'MainPID=(\d+)',x)[1] for x in mains})==3
for text in mains+[read('main-final.log')]:
    assert 'Root 1048696:12970533' in text
    assert '33ccbf078385e7489ecaede8366cbc1e2dbb55799395c60f6b90b680953a9959  /etc/machine-id' in text
    assert 'CapEff:\t0000000000000400' in text and 'NoNewPrivs:\t1' in text
    assert 'lease /run/kura-key-service/writers/lease.lock' in text and 'Recovery HTTPS 200' in text
artifacts=load('formal-artifacts.json')
assert artifacts[0]['sha256']=='44a23eeb0bda4fc1b7b407807744f798923a3e1139ca1120d6b49927261b217a'
assert artifacts[0]['source']==read('container-revision').strip()=='f5e7571909a134ccccd4a4531e207114ec8b20eb'
assert 'Debian order 3.0.0~git20261203113148.f5e7571-1 > 3.0.0~git20261203104213.d4935dc-1' in read('upgrade-container.log')
metadata=load('package-metadata.json');assert 'kura-core-osgi-api2' in metadata['packages']
assert len(metadata['jars'])==2
provider=next(x for x in metadata['jars'] if 'descriptor' in x)
assert provider['descriptor']==read('containerinstance.xml') and ET.fromstring(provider['descriptor']).get('immediate')=='true'
payloads=[x.split('\t') for x in read('installed-payloads.tsv').splitlines() if x.startswith('PAYLOAD\t')]
assert len(payloads)==267
assert sorted(x['sha256'] for x in load('dp-payloads.json'))==sorted(x[2] for x in payloads if x[1]=='container')
assert {x['sha256'] for x in metadata['jars']}=={x[2] for x in payloads if x[1]=='container'}
assert len([x for x in read('installed-payloads.tsv').splitlines() if x.startswith('DELAYED\t')])==3
census=load('factory-census-delta.json');assert census['historical_count']==11 and census['count_after_this_descriptor_replacement']==10 and factory not in census['remaining_in_same_historical_set']
tests=load('full-test-summary.json');assert sum(int(x['tests']) for x in tests)==137
assert all(x['failures']==x['errors']==x['skipped']=='0' for x in tests)
assert load('cache-api.json')['sha256']=='848934f92cae06ba8edeb05cf3cd07599e0ecea47fb9404bb46f4d392eb58f34'
assert len(load('source-lineage.json'))==7 and all(x['clean'] and x['branch']=='heyoulin-kura' for x in load('source-lineage.json'))
assert read('actual-api-selection.log').count('Using Docker API 1.44')==5
assert read('protected-before.txt')==read('protected-after.txt')
park=load('parked-state.json');assert (park['Status'],park['Pid'],park['ExitCode'],park['OOMKilled'])==('exited',0,130,False)
assert 'poweroff.target' in read('pid1-shutdown.txt') and 'Powering off.' in read('pid1-shutdown.txt')
cold=load('cold-read.json');assert len(cold)==15
for row in cold:
    if '/configuration-dispatch-journal-v1/' in row['path']:
        relative=row['path'].split('/configuration-dispatch-journal-v1/')[1]
        assert (row['mode'],row['uid'],row['gid'])==('0o600',993,990)
        assert row['sha256']==hashlib.sha256((root/'journal'/relative).read_bytes()).hexdigest()
    else:
        file=next(x for x in load('data-park.json')['files'] if x['name']==Path(row['path']).name)
        assert row['sha256']==file['sha256']
expected={'browser-inspect-engine':'1','browser-create-instance':'1','baseline-business-http':'7','baseline-cold-business-http':'7','artifact-name-assumption':'1','upgrade-label-guard-before-dispatch':'1','lineage-field-assumption':'1','shell-special-variable-before-business-read':'1','offline-verifier-kind-assumption':'1','raw-evidence-whitespace-check':'2'}
for name,code in (line.split('\t') for line in read('exit-codes.tsv').splitlines()):assert code==expected.get(name,'0'),(name,code)
cleanup=load('local-cleanup.json');assert cleanup['directory_reduction_kib']==27456 and cleanup['host_free_delta_kib']==2920
assert load('guest-cleanup.json')['allocated_kib']==183496
print('R207 real GWT, original ID, no-consumer startup, cold/disable/re-enable data, 267 payloads, 137 tests and protected scenes verified')
