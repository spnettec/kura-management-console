#!/usr/bin/env python3
"""R307: the R306 pass is transient; the steady-state review is UNSUPPORTED on the release-set gateways (gw-2 after relink, gw-3 never)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
r = text('rm-eth.log'); assert 'put-r305bis\t200' in r and 'net.interfaces= y306wan,y306vlan,y306eth' in r and '{"error": "UNSUPPORTED"}' in r
g = text('gw3-prep2.log'); assert '"rootProvisioned": true' in g and 'Setting up kura-management-nm-observer (0.1.0~r289.017f799-1)' in g
s = text('gw3-rest2.log'); assert 'put-r305bis\t200' in s and 'kura-y307vlan-connection:y307vlan:activated' in s and 'kura-y307wan-connection:y307wan:activated' in s
assert 'active active active' in s and '{"error": "UNSUPPORTED"}' in s
t = text('timing.log'); assert t.count('{"error": "UNSUPPORTED"}') == 7 and 'put-r305bis\t200' in t
f = text('final-gw3.log'); assert 'active active active active' in f and "net.interfaces= y307vlan,y307wan" in f
print('R307: the R306 pass was transient; after relink gw-2 and the identically configured gw-3 are UNSUPPORTED in steady state (2..60 s); '
      'ethernet profiles cannot be removed via REST once owned; 5/12')
