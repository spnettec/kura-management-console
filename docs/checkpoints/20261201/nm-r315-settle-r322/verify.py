#!/usr/bin/env python3
"""R322: after Kura's NM devices appear late, the takeover review recovers by itself (INTERNAL -> transient CONFLICT -> pass ~104 s after relink) with no Kura restart."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
b = text('boot-state.log'); assert 'active active active inactive inactive' in b and b.splitlines()[3] == '0'  # Kura up, no y289 link
n = text('review-no-devices.log'); assert '{"error": "UNSUPPORTED"}' in n and 'UNSUPPORTED: NM bus source unavailable' in n
w = text('review-no-devices-wait.log'); assert w.count('{"error": "UNSUPPORTED"}') == 3
a = text('review-after-relink.log'); assert a.count('{"error": "INTERNAL"}') == 3
r = text('agent-restart.log'); assert '{"error": "INTERNAL"}' in r  # an Agent restart does not clear it
k = text('kura-model-after-relink.log'); assert 'Could not obtain device for y289' in k and 'Roll-back to cached configuration' in k and '-> {"result"' in k  # passes later without a Kura restart
v = text('variant-b.log')
lines = [l for l in v.splitlines() if 'pre-relink' in l or '{"error"' in l or '{"result"' in l or 'relink-done' in l]
assert lines[0].endswith('{"error": "UNSUPPORTED"}') and lines[2].endswith('relink-done')
internal = [l for l in lines if 'INTERNAL' in l]; assert len(internal) == 8 and lines[-2].endswith('{"error": "CONFLICT"}') and lines[-1].endswith('{"result": {"preparationSource": {"firewallFence": {"kind": ') 
assert '00:01:39 relink-done' in v and lines[-1].startswith('00:03:23')
s = text('settle-final.log'); assert '-> {"result": {"preparationSource' in s
f = text('final.log'); assert '-> {"result":' in f and 'active active active active' in f and 'since Sun 2026-12-06 08:01:13 CST' in f
print('R322: late NM devices -> review INTERNAL x8, one transient CONFLICT, then passes 104 s after relink with no Kura restart (Agent restart does not matter); '
      'R315 needs no Kura restart, only a diagnosability decision for the settle window; 5/12')
