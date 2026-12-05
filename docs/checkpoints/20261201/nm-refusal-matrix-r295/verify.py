"""Cold-check R295: seven refused proposals leave NetworkManager, nft, the address and the transaction slot untouched."""
from pathlib import Path
import json
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('exit-codes.tsv').splitlines() if '\t' in l)
for name in ('boot7-observe', 'boot7-relink', 'refusal-matrix', 'final-state', 'park'): assert exits[name] == '0', name
assert '"state":"REBOUND"' in text('boot7-observe.log') and 'refused=0 handover-refused=0' in text('boot7-observe.log')
m = json.loads(text('refusal-matrix.json'))
assert m['baseline'] == {'checkpoints': 'ao 0', 'edit': '203.0.113.3/24', 'generation': 3, 'label': 'baseline', 'transaction': False}
assert {k: v for k, v in m['after'].items() if k != 'label'} == {k: v for k, v in m['baseline'].items() if k != 'label'}
assert [(c['case'], c['error']) for c in m['cases']] == [
    ('nat-matrix-differs', 'FORBIDDEN'), ('confirmation-window-unreviewed', 'INVALID_ARGUMENT'), ('unknown-interface', 'FORBIDDEN'),
    ('malformed-address', 'INVALID_ARGUMENT'), ('stale-source-digest', 'CONFLICT'), ('confirm-unknown-transaction', 'CONFLICT'), ('apply-unknown-transaction', 'CONFLICT')]
assert 'REFUSAL-MATRIX 7 cases refused' in text('refusal-matrix.log')
final = text('final-state.log')
for needle in ('d69bb7f8-0333-4a29-9e64-bd4500e1d141', 'Main 1063 uid 999 nnp 1 lease /run/kura-key-service/writers/lease.lock', 'refused=0 handover-refused=0 dhcp-refused=0', '203.0.113.3/24', 'https=302', 'parked'):
    assert needle in final, needle
print('R295: 7 refused proposals (FORBIDDEN/INVALID_ARGUMENT/CONFLICT) with checkpoints, nft generation, address and transaction slot unchanged on the owned OrbStack gateway')
