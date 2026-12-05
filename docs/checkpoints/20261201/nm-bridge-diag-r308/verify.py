#!/usr/bin/env python3
"""R308: a diagnostic management bridge with refusal logging is rejected by the Agent pairing guard (INTERNAL); original restored."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
assert '729c66146d911cda1d5c35573c3cdc13fa49c740' in (text('bridge-diag.patch')) and 'kura-networking.parent' in text('build3.log')
s = text('swap.log'); assert 'bridge sha f7e7ebcc18e47ff4f248da0adbe87c42bfebca66a0c47b4c47f3f1adabc30d4a' in s and 'kura gwt 302' in s
d = text('diag.log'); assert '{"error": "INTERNAL"}' in d and 'R308-DIAG' not in d.split('observer')[0]
r = text('restore-bridge.log'); assert 'restored sha 55d18528083ba60b' in r and '{"error": "UNSUPPORTED"}' in r and 'active active' in r
print('R308: diagnostic bridge jar (f7e7ebcc) -> Agent pairing guard INTERNAL, no Core-side refusal log; original bridge restored, review back to UNSUPPORTED; 5/12')
