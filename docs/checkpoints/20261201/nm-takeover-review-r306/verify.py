#!/usr/bin/env python3
"""R306: review needs (a) the observer to list every Kura-owned interface and (b) a WAN in the Kura config; an ethernet-type profile then yields CONFLICT."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
o = text('obs-gw2.log'); assert o.count('{"result": {"preparationSource"') == 3
v3 = text('vlan-rest3.log'); assert '{"error": "UNSUPPORTED"}' in v3
v5 = text('vlan-rest5.log'); assert 'kura-y306vlan-connection:y306vlan:activated' in v5 and 'type=vlan parent=y306trunk' in v5
assert v5.count('{"error": "UNSUPPORTED"}') == 2
w = text('add-wan-vlan.log'); assert '198.51.100.1/24' in w and w.count('{"error": "UNSUPPORTED"}') == 1 and '{"result": {"preparationSource"' in w
e = text('add-eth.log'); assert 'eth type=802-3-ethernet' in e and '{"error": "CONFLICT"}' in e and '{"error": "UNSUPPORTED"}' in e
r = text('eth-retry.log'); assert r.count('{"error": "CONFLICT"}') == 3 and 'CONFLICT: native writer broker review' in r
s = text('step1.log'); assert 'net.interfaces= eth0,y304lan' in s
f = text('final-gw2.log'); assert 'active active active active' in f and 'network-owner-agent' in f and 'operation.id' in f
print('R306: observer must cover every Kura-owned interface and a WAN must exist for the review to pass (VLAN LAN + VLAN WAN -> result); '
      'adding an ethernet-type profile -> persistent CONFLICT: native writer broker review; R305 reading corrected; 5/12')
