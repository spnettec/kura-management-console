"""Confirm the complete observed Kura matrix through the installed writer."""
import hashlib
from pathlib import Path

source_helpers = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source_helpers, 'typed writer helpers', 'exec'))
wan_a = Path('wan').read_text().strip()
wan_b = Path('wan-b').read_text().strip()
assert len({PRIMARY, SECONDARY, wan_a, wan_b}) == 4
assert local('remote.status', None)['result']['enabled'] is False
assert local('network.nm.writer.review', {'handoverOperationId': HANDOVER})['result']['ownership'] == 'CURRENT_CORE_VERIFIED'
profile_uuid = Path('lan.profile').read_text().strip()
verify('192.0.2.10', 0)
store = ROOT / 'nm'
lease = ROOT / 'nm-ownership' / f'{HANDOVER}.lease.json'
lease_before = lease.read_bytes()
assert not (store / 'transaction.json').exists()
assert not (store / 'nat-confirmed.json').exists()
source = writer('matrix-source', 'source')


def proposal(nat):
    return {'sourceDigest': source['sourceDigest'], 'confirmSeconds': 120, 'nat': nat,
            'changes': [{'interface': SECONDARY, 'ipv4': {'method': 'manual',
                'addresses': [{'address': '192.0.2.12', 'prefix': 24}], 'gateway': None, 'dns': [],
                'ignoreAutoDns': True, 'ignoreAutoRoutes': True, 'wanPriority': None}}]}


single_wan = local('network.nm.writer.execute', {'handoverOperationId': HANDOVER,
    'command': {'action': 'prepare', 'proposal': proposal({'wan': wan_a, 'lan': [SECONDARY]})}})
assert single_wan == {'error': 'FORBIDDEN'}, single_wan
assert not (store / 'transaction.json').exists()
verify('192.0.2.10', 0)
print('Single-WAN proposal omitted an observed WAN and was rejected before checkpoint creation', flush=True)

matrix = {'schemaVersion': 2, 'pairs': [{'lan': SECONDARY, 'wan': name} for name in sorted((wan_a, wan_b))]}
prepared = writer('matrix-prepare', 'prepare', proposal=proposal(matrix))
op = prepared['operationId']
Path('matrix-operation.id').write_text(op + '\n')
assert prepared['state'] == 'PREPARED'
assert writer('matrix-apply', 'apply', operationId=op)['state'] == 'WAIT_CONFIRM'
verify('192.0.2.12', 1)
table = output('nft', '-j', '-a', '-p', 'list', 'table', 'inet', 'yofc_nm')
Path('evidence/matrix-table-pending.json').write_text(table + '\n')
actual = []
for row in json.loads(table)['nftables']:
    if 'rule' in row:
        rule = row['rule']
        assert rule['comment'] == 'yofc nm auto'
        assert rule['expr'][2] == {'masquerade': None}
        actual.append(tuple(expr['match']['right'] for expr in rule['expr'][:2]))
assert actual == [(SECONDARY, name) for name in sorted((wan_a, wan_b))], actual
assert writer('matrix-confirm', 'confirm', operationId=op, token=prepared['token'])['state'] == 'COMMITTED'
verify('192.0.2.12', 0)
writer('matrix-archive', 'archive', operationId=op)
assert not (store / 'transaction.json').exists()
receipt = store / 'history' / f'{op}.receipt.json'
marker = json.loads((store / 'nat-confirmed.json').read_text())
assert marker['nat'] == matrix and marker['operation_id'] == op
assert marker['receipt_sha256'] == hashlib.sha256(receipt.read_bytes()).hexdigest()
assert lease.read_bytes() == lease_before
print('Archived matrix', json.dumps(matrix), 'receipt SHA-256', marker['receipt_sha256'], flush=True)
