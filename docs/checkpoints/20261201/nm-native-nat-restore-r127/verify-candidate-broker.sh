#!/bin/bash
set -euo pipefail
umask 077
cd /srv/yofc-r124
bash r127/retained-identities.sh "$1" "$2"
python3 -B - <<'PY'
from pathlib import Path
from time import sleep
helpers=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(helpers,'typed writer helpers','exec'))
for wait in range(50):
    result=local('agent.status',None).get('result',{})
    if result.get('agentAvailable') and result.get('kuraAvailable'):
        break
    sleep(1)
else:
    raise AssertionError('current JVM user service has not registered')
assert local('remote.status',None)['result']['enabled'] is False
r = local('network.nm.writer.review', {'handoverOperationId':HANDOVER})
print('Registered writer review', r.get('error'), r.get('result',{}).get('ownership'), flush=True)
assert r.get('result',{}).get('ownership')=='CURRENT_CORE_VERIFIED'
profile_uuid=Path('lan.profile').read_text().strip()
verify('192.0.2.12',0)
before=output('nft','-j','-a','-p','list','table','inet','yofc_nm')
trial('r127-cold-successor','192.0.2.16','rollback','ROLLED_BACK','192.0.2.12')
assert output('nft','-j','-a','-p','list','table','inet','yofc_nm')==before
print('Archived post-cold real broker rollback preserved the original NAT table',flush=True)
PY
bash r127/retained-identities.sh "$1" "$2"
