#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
cd /srv/yofc-r128
python3 -B - <<'PY'
from hashlib import sha256
from pathlib import Path
help_source = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(help_source, 'typed writer helpers', 'exec'))
op = Path('matrix-operation.id').read_text().strip()
assert json.loads(Path('broker-matrix-confirm.raw').read_text())['result']['state'] == 'COMMITTED'
assert 'result' in json.loads(Path('broker-matrix-archive.raw').read_text())
profile_uuid = Path('lan.profile').read_text().strip()
verify('192.0.2.12', 0)
store = ROOT / 'nm'
receipt = store / 'history' / f'{op}.receipt.json'
assert not (store / 'transaction.json').exists()
owner = json.loads((store / 'nat-confirmed.json').read_text())
expected = {'schemaVersion': 2, 'pairs': [{'lan': SECONDARY, 'wan': name} for name in
            sorted((Path('wan').read_text().strip(), Path('wan-b').read_text().strip()))]}
assert owner['operationId'] == op and owner['receiptSha256'] == sha256(receipt.read_bytes()).hexdigest()
assert owner['nat'] == expected
assert local('network.nm.writer.review', {'handoverOperationId':HANDOVER})['result']['ownership'] == 'CURRENT_CORE_VERIFIED'
assert local('remote.status', None)['result']['enabled'] is False
kernel = Path('evidence/matrix-table-pending.json').read_text().strip()
assert kernel == output('nft','-j','-a','-p','list','table','inet','yofc_nm')
print('Confirmed original archived matrix', op, 'receipt SHA-256', owner['receiptSha256'])
print(json.dumps(expected, sort_keys=True))
PY
