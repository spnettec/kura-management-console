import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

case = Path('/srv/yofc-r130')
out = case / 'r132'
root = Path('/var/lib/kura-management-nm-writer')
parent = json.loads((case/'prepare.raw').read_bytes())['result']
op = (case/'operation.id').read_text().strip()
boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert op == parent['operationId'] == '5721ad94-fcaa-44b6-98f9-001e6f173b94'
assert (root.stat().st_dev,root.stat().st_ino) == (2050,2884298)
base = ['/usr/sbin/runuser','--user','root','--group','kura-management','--','/usr/bin/yofc-management-agent']
def call(phase, *args, ok=True, token=None):
    approval = json.dumps({'confirmationToken':parent['confirmationToken'] if token is None else token})
    r = subprocess.run(base+['native-nm-startup',op,phase,*args],input=approval,text=True,capture_output=True,timeout=150)
    if not ok:
        assert r.returncode == 1 and not r.stdout,(phase,r.returncode)
        print('拒绝',phase,r.stderr.strip()[:240],flush=True)
        return r.stderr
    assert r.returncode == 0,(phase,r.stderr)
    return json.loads(r.stdout)
def save(name,value):
    with (out/name).open('x') as f:
        json.dump(value,f,sort_keys=True,separators=(',',':'))
def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def files():
    names = ['nm-ownership/retirement.json','nm-ownership/transaction.json','firewall/imported-confirmed.json',
             'nm/nat-confirmed.json',f'nm-ownership/{op}.lease.json',f'firewall/boot-restore/{boot}.receipt.json']
    return [(name,(root/name).stat().st_ino,hashfile(root/name)) for name in names]
def rules():
    return json.loads(subprocess.check_output(['/usr/sbin/nft','-j','-a','-p','list','ruleset']))
def normalized(value):
    if isinstance(value,list): return [normalized(v) for v in value]
    if isinstance(value,dict):
        if set(value)=={'counter'} and isinstance(value['counter'],dict):
            return {'counter':{k:(0 if k in ['bytes','packets'] else v) for k,v in value['counter'].items()}}
        return {k:normalized(v) for k,v in value.items()}
    return value
def grouped(doc):
    groups=defaultdict(list)
    for item in doc['nftables']:
        if 'rule' in item:
            r=normalized(item['rule'])
            groups[r['family'],r['table'],r['chain']].append(r)
    return groups
def original_compat(actual):
    planpath=root/'nm-ownership'/f'{op}.intent.json'
    plan=json.loads(planpath.read_bytes())
    transfer=plan['baseline']['nativeTransfer']
    assert transfer['operationId']==op
    old=grouped(transfer['original'])
    got=grouped(actual)
    for k,before in old.items():
        assert len(got[k])==len(before),k
        for a,b in zip(before,got[k]):
            assert {x:y for x,y in a.items() if x!='handle'}=={x:y for x,y in b.items() if x!='handle'},k
    assert set(got)-set(old)=={('inet','yofc_nm','postrouting')}
    assert len(got['inet','yofc_nm','postrouting'])==2
    return sum(map(len,old.values()))
before=files()
if sys.argv[1]=='apply':
    assert call('retired-inverse-original')['state']=='NO_APPROVAL'
    live=rules()
    review=call('retired-inverse-review')
    sha=review.pop('reviewSha256')
    assert hashlib.sha256(json.dumps(review,sort_keys=True,separators=(',',':')).encode()).hexdigest()==sha
    assert review['physicalEpoch']['bootId']==boot and review['ruleAndPolicyCommands']==120
    assert 'CONFLICT' in call('retired-inverse-prepare','0'*64,ok=False)
    assert 'FORBIDDEN' in call('retired-inverse-apply',sha,ok=False,token='0'*32)
    assert 'NOT_FOUND' in call('retired-inverse-apply',sha,ok=False)
    prep=call('retired-inverse-prepare',sha)
    assert prep==call('retired-inverse-prepare',sha) and prep['kernelEffect'] is False
    assert normalized(live)==normalized(rules()) and before==files()
    print('已准备并重复读取，内核和原回执保持',sha,flush=True)
    save('review.json',{**review,'reviewSha256':sha})
    save('before-nft.json',live)
    # Drop the first success payload at the caller. The next client can learn
    # the result only from the installed original operation and its readback.
    sent=subprocess.run(base+['native-nm-startup',op,'retired-inverse-apply',sha],
        input=json.dumps({'confirmationToken':parent['confirmationToken']}),text=True,
        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=150)
    assert sent.returncode==0,sent.stderr
    reply=call('retired-inverse-original')
    assert reply==call('retired-inverse-apply',sha)
    print('首次调用退出 0，客户端丢弃返回体，同号查询与重复执行一致',flush=True)
    save('original-applied.json',reply)
else:
    reply=call('retired-inverse-original')
    assert reply==json.loads((out/'original-applied.json').read_bytes()) and reply['physicalEpoch']['bootId']!=boot
    assert subprocess.check_output(['systemctl','show','-P','Result','kura-management-nm-firewall-boot.service'],text=True).strip()=='success'
    assert call('retired-inverse-apply',reply['reviewSha256'],ok=False).find('OUTCOME_UNKNOWN')>=0
current=json.loads((root/'firewall'/f'retired-inverse-{boot}-receipt.json').read_text())
assert current['physicalEpoch']['bootId']==boot and current['state']=='RETIRED_INVERSE_APPLIED'
assert current['readback']['restoredOriginalRules']==120 and current['readback']['retainedRules']==45
active=rules()
count=original_compat(active)
for phase in ('restore','publish-networking-baseline'):
    result=json.loads(subprocess.check_output(base+['native-nm-firewall-boot',phase]))
    assert result==current,phase
assert before==files() and normalized(active)==normalized(rules())
agentpid=subprocess.check_output(['systemctl','show','-P','MainPID','kura-management-agent-v2.service'],text=True).strip()
status=Path('/proc',agentpid,'status').read_text().splitlines()
facts={k:v.strip() for line in status for k,sep,v in [line.partition(':')] if k in ('Uid','CapEff','NoNewPrivs')}
assert set(facts['Uid'].split())=={'995'} and int(facts['CapEff'],16)==0 and facts['NoNewPrivs']=='1'
print(json.dumps({'boot':boot,'kernelRulesAtOriginalPositions':count,'agent':facts,'receipt':current,'preservedOriginalFiles':len(before)},sort_keys=True),flush=True)
