"""Verify R259 sanitized evidence, without contacting any live target."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent

def read(name):
    return (root/name).read_text()

def doc(name):
    return json.loads(read(name))

def lines(name):
    return read(name).strip().splitlines()

def tasks(phase):
    return [line.split('|') for line in lines(phase+'-task-rows.txt')]

def csr_key(path):
    subprocess.run(['openssl','req','-in',root/path,'-verify','-noout'],check=True,
                   stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return subprocess.check_output(['openssl','req','-in',root/path,'-pubkey','-noout'])

def cert(path):
    pub=subprocess.check_output(['openssl','x509','-in',root/path,'-pubkey','-noout'])
    der=subprocess.check_output(['openssl','x509','-in',root/path,'-outform','DER'])
    return pub,sha256(der).hexdigest()

initial,renewed,offline,live=[doc(name+'-center.json') for name in
                            ('bound','renewed-before','restored-off','restored-on')]
assert initial['id']==renewed['id']==offline['id']==live['id']
assert renewed['bindingGeneration']==offline['bindingGeneration']==live['bindingGeneration']==2
assert initial['bindingGeneration']==1
assert renewed['certificateSha256']==offline['certificateSha256']==live['certificateSha256']
assert initial['certificateSha256']!=live['certificateSha256']
assert initial['online'] and renewed['online'] and live['online'] and not offline['online']
assert live['kuraAvailable'] is True
key1=csr_key('gateway.csr')
key2=csr_key('gateway-renewed.csr')
pub1,der1=cert('gateway-first-leaf.pem')
pub2,der2=cert('gateway-renewed-leaf.pem')
assert key1==pub1 and key2==pub2 and key1!=key2
assert der1==initial['certificateSha256'] and der2==live['certificateSha256']
assert read('gateway-renewed.csr')==read('active-csr-after.pem')
assert read('identity-in.txt')==read('original-csr.log')
approval=doc('center-original-renewal-approval.json')
original=doc('gwt-renewal-original-observation.json')
assert approval['state']==original['state']=='APPLIED'
assert approval['previousCertificateSha256']==original['previousCertificateSha256']==der1
assert approval['certificateSha256']==original['certificateSha256']==der2
assert approval['previousBindingGeneration']==original['previousBindingGeneration']==1
assert approval['bindingGeneration']==original['bindingGeneration']==2
retained=doc('retention-summary.json')
assert retained['original_request']==read('gateway-original-request-id.txt').strip()
assert retained['enrollment']['requestId']==original['requestId']==read('gateway-renewal-request-id.txt').strip()
assert retained['original_request']!=original['requestId']
assert retained['enrollment']['bindingGeneration']==2
assert retained['business_inputs']==['results.sqlite','results.sqlite-wal']
assert retained['inventory']['executionStates']=={'SUCCEEDED':2}
assert retained['inventory']['unresolvedExecutions']==0 and not retained['inventory']['replayPerformed']
assert not retained['inventory']['recordsChanged'] and retained['native_uid']>0 and retained['no_new_privileges'] is True
first,before,after=[tasks(phase) for phase in ('first','before','after')]
assert len(first)==1 and len(before)==2 and len(after)==4
assert first[0] in before and all(row in after for row in before)
assert sorted(row[3] for row in before)==['1','2']
assert all(row[1]=='SUCCEEDED' for row in after)
assert len({row[0] for row in after})==4
paired=[json.loads(row) for row in lines('after-dispatch.jsonl')]
operations={'agent.status':'1','kura.snapshot.list':'3'}
assert {row['operation'] for row in paired}==set(operations)
assert all(row['accepted']==202 for row in paired)
assert {row[0]:(row[2],row[3]) for row in after if row not in before}=={
    row['id']:(operations[row['operation']],'2') for row in paired}
old_registration,new_registration=[read(phase+'-registration.txt').strip().split('|') for phase in ('before','after')]
assert old_registration[:3]==new_registration[:3]==[live['id'],'2',der2]
assert old_registration[3] and new_registration[3] and old_registration[3]!=new_registration[3]
assert read('before-db-key-check.txt')==read('after-db-key-check.txt')
assert read('before-center-state.txt')==read('after-center-state.txt')
assert read('cold-before-peers.txt')==read('cold-offline-peers.txt')==read('cold-after-peers.txt')==read('restored-peers.txt')
early,later=[lines('cold-'+phase+'-site.txt') for phase in ('before','after')]
assert len(early)==len(later)==4 and early[:3]==later[:3] and early[3]!=later[3]
assert early[0]==f"Root {retained['root']['device']}:{retained['root']['inode']}"
assert early[1]==retained['root']['boot']
assert 'Stopped original Root retains' in read('cold-original-proof.log')
assert 'superseded enrollment exit=1' in read('joint-prepare.log')
status=[json.loads(line) for line in lines('joint-agent-configure.log') if line.startswith('{')]
assert status==[dict(schemaVersion=1,requestId=retained['operation'],state='APPLIED',
                    unitStarted=False,replayed=False)]*2
count=int(re.search(r'(\d+) preserved original file checks',read('joint-agent-configure.log'))[1])
assert count>=65
assert 'Recovery HTTPS 200' in read('legal-main.log')
assert read('installed-payload.log').count('PAYLOAD\t')==265
result=dict(line.split('\t') for line in lines('exit-codes.tsv'))
assert all(result[phase]=='0' for phase in ('apply-renewal','renewed-task','cold-original-proof',
    'joint-core-configure','joint-agent-unpack','joint-agent-configure','observe-restored-on','after-tasks','original-csr'))
print(f'R259 verified both CSR and certificate pairs, new PID 1 with the original Linux boot, '
      f'four center task rows, {count} preserved file checks, and 265 installed payloads.')
