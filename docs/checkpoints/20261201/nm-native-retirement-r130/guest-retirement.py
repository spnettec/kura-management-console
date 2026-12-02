"""Exercise retirement and exact historical reads in the new isolated fixture."""
import hashlib
import json
from pathlib import Path
from time import sleep
import subprocess
import uuid

helpers = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(helpers, 'installed typed writer procedure', 'exec'))
parent = json.loads(Path('prepare.raw').read_text())['result']
token = parent['confirmationToken']
assert parent['operationId'] == HANDOVER
program = '/usr/bin/yofc-management-agent'
root_group = ['/usr/sbin/runuser', '--user', 'root', '--group', 'kura-management', '--']
cli = [*root_group, program, 'native-nm-startup', HANDOVER]
bootcli = [*root_group, program, 'native-nm-firewall-boot']
profile_uuid = Path('lan.profile').read_text().strip()
boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
old_fences = [Path('/etc/kura') / name for name in ('firewall-owner-agent', 'network-owner-agent')]
retirement = ROOT/'nm-ownership'/'retirement.json'
protected = old_fences + [ROOT/'nm-ownership'/'transaction.json', ROOT/'nm-ownership'/'confirmed.json',
    ROOT/'nm-ownership'/f'{HANDOVER}.lease.json', ROOT/'firewall'/'imported-confirmed.json',
    ROOT/'nm'/'nat-confirmed.json',
    ROOT/'nm'/'history'/(Path('matrix-operation.id').read_text().strip()+'.receipt.json')]

def execute(command, **kwargs):
    return subprocess.run(command, capture_output=True, text=True, timeout=90, check=False, **kwargs)

def request(phase, confirmation=token):
    return execute([*cli, phase], input=json.dumps({'confirmationToken':confirmation}))

def denied(label, result, needle):
    assert result.returncode == 1 and not result.stdout and needle in result.stderr, (label,result.returncode,result.stderr)
    print(label, result.returncode, result.stderr.strip(), flush=True)

def main(name='kura.service'):
    return output('systemctl','show','-P','MainPID',name)

def review():
    return local('network.nm.writer.review', {'handoverOperationId': HANDOVER})['result']['ownership']

def wait_main():
    for delay in range(45):
        r = local('agent.status', None)
        if r.get('result',{}).get('kuraAvailable'):
            break
        sleep(1)
    assert r.get('result',{}).get('kuraAvailable')
    pid=main()
    assert int(pid)>1 and Path(f'/proc/{pid}/fd/9').readlink()==Path('/run/kura-key-service/writers/lease.lock')
    assert review()=='CURRENT_CORE_VERIFIED'
    return pid

def old_bytes():
    return [(str(path),path.stat().st_dev,path.stat().st_ino,hashlib.sha256(path.read_bytes()).hexdigest()) for path in protected]

def nat():
    return output('nft','-j','-a','-p','list','table','inet','yofc_nm')

assert not retirement.exists()
live=wait_main()
agent=main('kura-management-agent-v2.service')
nm=main('NetworkManager.service')
assert int(agent)>1 and int(nm)>1
assert local('remote.status',None)['result']['enabled'] is False
original=request('original')
assert original.returncode==0 and json.loads(original.stdout)['state']=='COMMITTED'
before=old_bytes()
matrix=nat()
denied('still running',request('retire'),'fixed startup unit has not stopped')
denied('wrong original token',request('retire','0'*32),'FORBIDDEN')
denied('no retirement yet',request('retirement-original'),'NOT_FOUND')
assert before==old_bytes() and not retirement.exists()

source=writer('retirement-block-source','source')
proposal={'sourceDigest':source['sourceDigest'],'confirmSeconds':150,'changes':[
  {'interface':SECONDARY,'ipv4':{'method':'manual','addresses':[{'address':'192.0.2.16','prefix':24}],
  'gateway':None,'dns':[],'ignoreAutoDns':True,'ignoreAutoRoutes':True,'wanPriority':None}}]}
pending=writer('retirement-block-prepare','prepare', proposal=proposal)
op=pending['operationId']
assert writer('retirement-block-apply','apply',operationId=op)['state']=='WAIT_CONFIRM'
verify('192.0.2.16',1)
subprocess.run(['systemctl','stop','kura.service'],check=True,timeout=90)
assert main()=='0'
denied('original active NetworkManager checkpoint',request('retire'),'unresolved joint NM transaction')
assert not retirement.exists()
verify('192.0.2.16',1)

subprocess.run(['systemctl','start','kura.service'],check=True,timeout=90)
assert wait_main()!=live
assert writer('retirement-block-rollback','rollback',operationId=op,token=pending['token'])['state']=='ROLLED_BACK'
writer('retirement-block-archive','archive',operationId=op)
verify('192.0.2.12',0)
assert old_bytes()==before and nat()==matrix
subprocess.run(['systemctl','stop','kura.service'],check=True,timeout=90)
assert main()=='0'
proof=request('stopped-source')
assert proof.returncode==0, proof.stderr
view=json.loads(proof.stdout)
assert view['operationId']==HANDOVER and view['physicalEpoch']['bootId']==boot
applied=request('retire')
assert applied.returncode==0, applied.stderr
result=json.loads(applied.stdout)
assert result['state']=='RETIRED' and result['operationId']==HANDOVER
assert result['stoppedSource']==view and result['kernelEffect'] is False and result['unitActionsIssued'] is False
assert result['retirementSha256']==hashlib.sha256(retirement.read_bytes()).hexdigest()
assert request('retirement-original').stdout==applied.stdout
assert request('original').stdout==original.stdout
denied('duplicate retirement',request('retire'),'native ownership retired')
denied('fresh source no longer grants authority',request('stopped-source'),'native ownership retired')
denied('installed Core start admission',execute([*bootcli,'check-core']),'native ownership retired')
attempt=execute(['systemctl','start','kura.service'])
condition=output('systemctl','show','-P','Result','kura.service')
assert condition=='exec-condition' and main()=='0', (attempt.returncode,condition,attempt.stderr)
assert main('kura-management-agent-v2.service')==agent and main('NetworkManager.service')==nm
verify('192.0.2.12',0)
assert before==old_bytes() and nat()==matrix
print('Retirement',json.dumps(result,sort_keys=True),flush=True)
print('Systemd Core attempted start',attempt.returncode,condition,'MainPID',main(),flush=True)
print('Original journals, fences, archived pending rollback, and actual NM and NAT retained',flush=True)
evidence=Path('evidence')
(evidence/'retirement-decision.json').write_text(applied.stdout)
(evidence/'retirement-source.sha256').write_text(''.join(f'{d}  {p}\n' for p,_,_,d in before))
