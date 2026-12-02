#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-retirement-r130-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r130
test "$(systemctl show -P MainPID kura.service)" = 0
test -f /var/lib/kura-management-nm-writer/nm-ownership/retirement.json
python3 -B - <<'PY'
from pathlib import Path
from collections import Counter
import json,subprocess
root=Path('/var/lib/kura-management-nm-writer')
operation=Path('operation.id').read_text().strip()
owner=json.loads((root/'firewall'/'imported-confirmed.json').read_text())
transfer=owner['nativeTransfer']
assert transfer['operationId']==operation
before=owner['kernel']['nftables']
after=json.loads(subprocess.check_output(['nft','-j','-p','-a','list','ruleset'],text=True))['nftables']
def tags(rows):
    return sum(obj.get('rule',{}).get('comment','').startswith('yofc-t-') for obj in rows)
def names(rows):
    return sorted((obj['table']['family'],obj['table']['name']) for obj in rows if 'table' in obj)
record={
    'operationId':operation,
    'originalRuleGroups':len(transfer['rules']),
    'originalSelectedRules':sum(len(group['original']) for group in transfer['rules']),
    'replacementRules':sum(len(group['replacement']) for group in transfer['rules']),
    'originalCommittedTransferTags':tags(before),
    'retiredColdTransferTags':tags(after),
    'originalTableKindCounts':dict(Counter(family for family,_ in names(before))),
    'retiredColdTableKindCounts':dict(Counter(family for family,_ in names(after))),
    'retiredColdAgentNatPresent':('inet','yofc_nm') in names(after)
}
assert record['originalCommittedTransferTags']>0 and record['retiredColdTransferTags']==0
assert record['retiredColdAgentNatPresent']
print(json.dumps(record,sort_keys=True))
PY
