from pathlib import Path
import json,subprocess,sys
root=Path(__file__).resolve().parents[1]
phase=sys.argv[1]
assert phase in ('fixed','cold','disabled','absent','reenabled')
identity=(root/'evidence/id').read_text().strip()
docker=['docker','--context','orbstack','exec',identity]
def run(args):return subprocess.check_output(docker+args,text=True)
assert run(['stat','-c','%d:%i','/']).strip()=='1048696:12970533'
assert run(['sha256sum','/etc/machine-id']).split()[0]=='33ccbf078385e7489ecaede8366cbc1e2dbb55799395c60f6b90b680953a9959'
logical=(root/'evidence/pid').read_text().strip()
children=run(['docker','ps','-aq','--no-trunc']).split()
expected=phase not in ('disabled','absent')
assert len(children)==(1 if expected else 0),children
if expected:
    child=json.loads(run(['docker','inspect',children[0]]))[0]
    assert child['Name']=='/'+logical and child['State']['Running'] and not child['State']['OOMKilled']
    assert not child['HostConfig']['Privileged'] and child['HostConfig']['NetworkMode']=='host'
    assert child['HostConfig']['Memory']==33554432
    assert (child['HostConfig']['CpuPeriod'],child['HostConfig']['CpuQuota'])==(100000,25000)
    assert len(child['Mounts'])==1 and child['Mounts'][0]['Name']=='r207-business' and child['Mounts'][0]['Destination']=='/data'
    selected={k:child[k] for k in ('Id','Name','Image','State','Mounts')}
    selected['resources']={k:child['HostConfig'][k] for k in ('Privileged','NetworkMode','Memory','CpuPeriod','CpuQuota')}
    (root/f'evidence/child-{phase}.json').write_text(json.dumps(selected,indent=2)+'\n')
result=subprocess.run(docker+['curl','--silent','--show-error','--max-time','3','http://127.0.0.1:18087/'],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
assert (result.returncode,result.stdout)==((0,'20701\n') if expected else (7,'')),(result.returncode,result.stdout,result.stderr)
(root/f'evidence/http-{phase}.json').write_text(json.dumps(dict(returncode=result.returncode,body=result.stdout,stderr=result.stderr),indent=2)+'\n')
with (root/'evidence/exit-codes.tsv').open('a') as out:out.write(f'business-read-{phase}\t0\n')
print(phase,'HTTP',result.returncode,'children',len(children),'read only')
