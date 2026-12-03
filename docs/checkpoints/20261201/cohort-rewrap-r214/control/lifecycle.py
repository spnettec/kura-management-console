"""Pinned original-id checkpoints for a disposable Root only."""
from pathlib import Path
import importlib.util
import json
import os
import re
import subprocess
import sys
import uuid

root=Path('/srv/yofc-r214')
spec=importlib.util.spec_from_file_location('local_client', root/'key-round-client.py')
client=importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)
sys.path.insert(0,'/opt/eclipse/kura/bin')
import kura_key_service as protocol

def exact_root():
    s=Path('/').stat()
    assert os.geteuid()==0 and f'{s.st_dev}:{s.st_ino}'==(root/'root').read_text().strip()
    assert client.sha(Path('/etc/machine-id'))==(root/'machine.sha256').read_text().split()[0]

def agent_state():
    out=subprocess.check_output(['systemctl','show','-p','MainPID','-p','InvocationID',
                                 'kura-management-agent-v2'],text=True)
    fields=dict(line.split('=',1) for line in out.splitlines())
    proc=Path('/proc')/fields['MainPID']
    status=dict(line.split(':',1) for line in (proc/'status').read_text().splitlines() if ':' in line)
    assert int(status['Uid'].split()[0])>0
    assert status['CapEff'].strip()=='0000000000000000' and status['NoNewPrivs'].strip()=='1'
    return fields

def seed():
    assert not (root/'baseline.json').exists()
    app=Path('/opt/eclipse/kura')
    paths=[app/'data'/f'provider-r214-{label}.p12' for label in ('a','b')]
    snapshot=max((x for x in (app/'user/snapshots').glob('snapshot_*.xml') if x.stem!='snapshot_0'),
                 key=lambda x:int(x.stem.split('_')[1]))
    client.store('baseline.json', {'provider':{str(x):client.sha(x) for x in paths},
                                   'snapshot':str(snapshot),'snapshotSha256':client.sha(snapshot),
                                   'agent':agent_state()})
    client.prepare(protocol)

def denied():
    assert not (root/'denied.json').exists()
    subprocess.run(['systemctl','stop','kura'],check=True)
    plan=json.loads((root/'publication-plan.json').read_text())
    admitted=str(uuid.uuid4()); operation=str(uuid.uuid4())
    realm=client.rpc(protocol,'gwt-sender-namespace')['namespaceSha256']
    request=dict(schema=1,action='generation-publish',operationId=operation,
                 preparationId=plan['preparationId'],verificationId=plan['verificationId'],
                 expectedRingSha256=plan['ringSha256'],expectedCohortSha256=plan['cohortSha256'])
    admission=dict(admissionId=admitted,source='local-admin',namespaceSha256=realm)
    client.store('denied.json',dict(operationId=operation,**admission))
    assert client.rpc(protocol,'sender-reserve',request=request,**admission)['state']=='RESERVED'
    try:
        client.rpc(protocol,'sender-command',request=request,**admission)
    except SystemExit as refused:
        assert refused.code==2
    else:
        raise AssertionError('Inactive writer must be refused')
    result=client.rpc(protocol,'sender-admission-read',**admission)
    original=client.rpc(protocol,'operation-read',operationId=operation)
    assert result['state']=='NOT_ADMITTED' and original['state']=='NOT_FOUND'
    state=json.loads((root/'rotation.json').read_text())
    assert client.source()==state['source']
    client.store('denied-proven.json',result)
    print(json.dumps({'admission':result,'native':original,'source':client.source()},sort_keys=True))

def publish():
    assert (root/'denied-proven.json').is_file()
    baseline=json.loads((root/'baseline.json').read_text())
    assert baseline['agent']==agent_state()
    state=json.loads((root/'rotation.json').read_text())
    original=json.loads((root/'publication-plan.json').read_text())
    current=client.rpc(protocol,'generation-publication-plan',preparationId=state['ids']['prepare'],
                       verificationId=state['ids']['verify'],expectedRingSha256=original['ringSha256'])
    assert current['cohortSha256']==original['cohortSha256']
    client.store('publication-plan-current.json',current)
    client.publish(protocol)
    client.start(protocol)

def rewrap(kind):
    b=json.loads((root/'baseline.json').read_text())
    p=json.loads((root/'publish-result.json').read_text())
    ns=json.loads((root/'publish-admission.json').read_text())['namespaceSha256']
    assert agent_state()==b['agent']
    assert client.source()=={'keySha256':p['activeKeySha256'],'ringSha256':p['ringSha256']}
    if kind=='provider-store':
        name='/opt/eclipse/kura/data/store.save'
        extras=[]
    else:
        name=b['snapshot']
        extras=[Path(name).stem.split('_')[1],b['snapshotSha256']]
    sha=client.sha(Path(name))
    if extras: assert sha==b['snapshotSha256']
    operation=str(uuid.uuid4())
    client.store(kind+'-operation.json',{'operationId':operation,'sourceSha256':sha,'path':name})
    args=['python3','-I','-B','/opt/eclipse/kura/bin/kura_key_service.py','--'+kind+'-rewrap']
    raw=subprocess.check_output(args+['apply',operation,ns,*extras],text=True)
    print(raw,end='')
    result=json.loads(raw)
    raw_original=subprocess.check_output(args+['read',operation,ns,*extras[:1]],text=True)
    print(raw_original,end='')
    original=json.loads(raw_original)
    assert result==original and result['state']=='SUCCEEDED' and result['publicationId']==p['operationId']
    assert result['originalSha256']==sha and result['currentSha256']==client.sha(Path(name))
    history=Path('/var/lib/kura-'+('provider' if kind=='provider-store' else 'snapshot')+'-rewrap')
    retained=history/operation/'original.save'
    info=retained.lstat()
    assert info.st_uid==0 and info.st_nlink==1 and info.st_mode&0o777==0o400
    assert client.sha(retained)==sha
    if kind=='provider-store':
        assert result['changed'] is True
        old=re.findall(r'^([^#!\n=][^\n=]*)=',retained.read_text(),re.M)
        new=re.findall(r'^([^#!\n=][^\n=]*)=(KURA2\.[a-f0-9]+\.)',Path(name).read_text(),re.M)
        assert len(old)==len(new) and len(old)>=2
        assert sorted(old)==sorted(k for k,_ in new)
        assert {prefix for _,prefix in new}=={'KURA2.'+p['activeKeySha256']+'.'}
        print(f'All {len(new)} store keys preserved and values rewrapped under the active key.')
    else:
        assert result['changed'] is True
    assert all(client.sha(Path(path))==digest for path,digest in b['provider'].items())
    client.store(kind+'-verified.json',{'actual':name,'retained':str(retained),'result':result})

def main():
    os.umask(0o077)
    exact_root()
    functions={'seed':seed,'denied':denied,'publish':publish,
               'provider':lambda:rewrap('provider-store'),'snapshot':lambda:rewrap('snapshot')}
    functions[sys.argv[1]]()

if __name__=='__main__':
    main()
