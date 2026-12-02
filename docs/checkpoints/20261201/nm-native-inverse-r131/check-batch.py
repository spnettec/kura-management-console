"""Independent check of the R130 one-for-one fixture using only retained inputs."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

source = json.loads(Path(sys.argv[1]).read_bytes())
review = json.loads(Path(sys.argv[2]).read_text().splitlines()[-1])
transfer = source['transfer']
cold = source['currentKernel']
assert transfer['operationId'] == review['operationId'] == source['handover']
assert source['bootId'] == review['physicalEpoch']['bootId']
assert source['retirementSha256'] == review['retirementSha256']
assert not transfer['policies']

def rows(snapshot):
    result = defaultdict(list)
    for entry in snapshot['nftables']:
        if 'rule' in entry:
            rule = entry['rule']
            result[rule['family'], rule['table'], rule['chain']].append(rule)
    return result

old = rows(transfer['original'])
new = rows(cold)
raw = {(v['family'],v['table'],v['chain'],v['handle']):v['payloadHex'] for v in transfer['original']['ruleFingerprints']}
groups = {tuple(g['chain'][k] for k in ('family','table','name')):g for g in transfer['rules']}
assert all(len(g['original']) == len(g['replacement']) for g in groups.values())
commands = []
foreign = moved = 0
for key in sorted(old):
    assert len(old[key]) == len(new[key])
    ids = groups[key]['original'] if key in groups else []
    for original, current in zip(old[key], new[key]):
        old_handle = original['handle']
        if old_handle not in ids:
            assert {k:v for k,v in original.items() if k!='handle'} == {k:v for k,v in current.items() if k!='handle'}
            foreign += 1
            continue
        moved += old_handle != current['handle']
        restored = {**original, 'handle':current['handle'], 'originalRawRule':raw[(*key,old_handle)]}
        commands.append({'replace': {'rule':restored}})
assert set(new)-set(old) == {('inet','yofc_nm','postrouting')}
assert sum(len(new[key]) for key in set(new)-set(old)) == 2
batch={'expectedGeneration':cold['kernelGeneration'],'nftables':commands}
if len(sys.argv)==4:
    with Path(sys.argv[3]).open('x') as out:
        json.dump(batch,out,sort_keys=True,separators=(',',':'))
digest=hashlib.sha256(json.dumps(batch,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert digest==review['batchSha256'] and len(commands)==review['ruleAndPolicyCommands']
print(json.dumps({'operationId':source['handover'],'bootId':source['bootId'],'retirementSha256':source['retirementSha256'],
    'currentBootReceiptSha256':source['bootReceiptSha256'],'originalImportSha256':source['importedConfirmedSha256'],
    'kernelGeneration':cold['kernelGeneration'],'reconstructedBatchSha256':digest,'mode':'original raw payload with current physical handle',
    'originalSelected':len(commands),'changedSelectedHandles':moved,'preservedForeign':foreign,'preservedAutomaticNat':2},sort_keys=True))
