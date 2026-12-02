"""Read-only observations after a normal boot of the retired acceptance gateway."""
import collections
import hashlib
import json
import os
import subprocess
from pathlib import Path

case = Path('/srv/yofc-r130')
os.chdir(case)
root = Path('/var/lib/kura-management-nm-writer')
boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
op = Path('operation.id').read_text().strip()
assert op == '5721ad94-fcaa-44b6-98f9-001e6f173b94'
assert (root.stat().st_dev,root.stat().st_ino) == (2050,2884298)
assert subprocess.check_output(['hostname'],text=True).strip() == 'yofc-nm-native-retirement-r130-20261202'
shell = subprocess.check_output
def prop(unit, name):
    return shell(['systemctl','show','-p',name,'--value',unit],text=True).strip()
assert prop('kura.service','MainPID') == '0' and prop('kura.service','Result') == 'exec-condition'
agent = prop('kura-management-agent-v2.service','MainPID')
status = dict(line.split(':',1) for line in Path(f'/proc/{agent}/status').read_text().splitlines() if ':' in line)
assert len(set(status['Uid'].split()))==1 and int(status['Uid'].split()[0])>0
assert int(status['CapEff'],16)==0 and int(status['NoNewPrivs'])==1
assert prop('NetworkManager.service','ActiveState')=='active'
helpers=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(helpers, 'installed typed writer procedure', 'exec'))
args={'handoverOperationId':op}
remote=local('remote.status',None)['result']['enabled']
assert remote is False
protected=[root/'nm-ownership/retirement.json', root/'firewall/imported-confirmed.json',root/'nm/nat-confirmed.json', root/'nm-ownership'/f'{op}.lease.json']
def hashes():
    return [hashlib.sha256(p.read_bytes()).hexdigest() for p in protected]
before=hashes()
review=local('network.nm.writer.review',args)
source=local('network.nm.writer.execute',{**args,'command':{'action':'source'}})
assert 'error' in source and 'result' not in source, source
assert 'error' in review or review['result'].get('writeEnabled') is False, review
assert before==hashes()
original=json.loads(protected[1].read_text())['nativeTransfer']
assert original['operationId']==op
receipt=json.loads((root/'firewall/boot-restore'/f'{boot}.receipt.json').read_text())
current=receipt['nativeReadback']
assert receipt['intent']['bootId']==boot
actual=json.loads(shell(['nft','-j','-a','-p','list','ruleset'],text=True))
def chains(snapshot):
    result=collections.defaultdict(list)
    for obj in snapshot['nftables']:
        if 'rule' in obj:
            rule=obj['rule']
            result[(rule['family'],rule['table'],rule['chain'])].append(rule)
    return result
def stable(obj):
    if isinstance(obj,list):
        return [stable(x) for x in obj]
    if isinstance(obj,dict):
        if set(obj) == {'counter'} and isinstance(obj['counter'],dict):
            return {'counter':{k:v for k,v in obj['counter'].items() if k not in ('bytes','packets')}}
        return {k:stable(v) for k,v in obj.items()}
    return obj
cold=chains(current)
live=chains(actual)
assert stable(dict(cold))==stable(dict(live)), 'current kernel differs from the acknowledged cold rule list'
old=chains(original['original'])
selected={ (g['chain']['family'],g['chain']['table'],g['chain']['name']):set(g['original']) for g in original['rules'] }
foreign=managed=foreign_new_handle=managed_new_handle=0
for key in old:
    historical=old[key]
    now=cold[key]
    assert len(historical)==len(now),(key,len(historical),len(now))
    for left,right in zip(historical,now):
        same_handle=left['handle']==right['handle']
        if left['handle'] in selected.get(key,set()):
            managed+=1
            managed_new_handle+=int(not same_handle)
        else:
            a,b=stable(left),stable(right)
            a.pop('handle')
            b.pop('handle')
            assert a==b, (key,'foreign rule projection differs')
            foreign+=1
            foreign_new_handle+=int(not same_handle)
extra=sorted(set(cold)-set(old))
assert all(family=='inet' and table=='yofc_nm' for family,table,_ in extra) and extra
assert len(original['original']['ruleFingerprints'])==managed+foreign and all(x.get('payloadHex') for x in original['original']['ruleFingerprints'])
assert all(x.get('payloadHex') for x in current['ruleFingerprints'])
print(json.dumps({'boot':boot,'operationId':op,'agentUid':int(status['Uid'].split()[0]),'capEff':0,'noNewPrivs':1,'remoteEnabled':remote,'retiredReview':review,'retiredSource':source,'retirementSha256':before[0],'originalRules':managed+foreign,'managedRulesAtOriginalPositions':managed,'managedHandlesChanged':managed_new_handle,'foreignRulesAtOriginalPositions':foreign,'foreignHandlesChanged':foreign_new_handle,'newNatChains':[list(v) for v in extra],'originalRawRuleCount':len(original['original']['ruleFingerprints']),'currentRawRuleCount':len(current['ruleFingerprints']),'generation':current['kernelGeneration']},sort_keys=True))
