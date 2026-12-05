#!/usr/bin/env python3
"""R305: on the release set the handover review turns UNSUPPORTED as soon as Kura owns any ethernet-type NM profile; zero-interface state passes (R304)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
l = text('lan-services7.log')
assert 'put-r305lan\t200' in l and "'dhcpServer4.enabled': True" in l and 'kura-y304lan-connection:y304lan:activated' in l and '192.0.2.1/24 2001:db8:304:1::1/64' in l
c = text('commission4.log'); assert 'UNSUPPORTED' in c and '"enabled": True' in c
o = text('obs-flip.log'); assert o.count('{"error": "UNSUPPORTED"}') == 3
b = text('bisect3.log')
for label in ('0-eth0-wan-only', 'a-lan-v4', 'b-dhcp', 'c-v6-lan', 'd-open-ports'):
    assert f'{label} put-r305bis\t200' in b and 'UNSUPPORTED' in b.split(label)[1].splitlines()[0], label
s = text('settle.log'); assert 'active active active' in s and '{"error": "UNSUPPORTED"}' in s
k = text('kura-chains.log'); assert "('ip', 'filter') 8" in k and "('ip6', 'nat') 11" in k
v = text('vlan-test.log'); assert 'put-r305bis\t200' in v and '{"error": "UNSUPPORTED"}' in v
vs = text('vlan-state.log'); assert 'kura-y304lan-connection type=802-3-ethernet' in vs and "'net.interfaces': 'eth0,y304lan'" in vs
f = text('final-r305.log'); assert 'active active active active' in f and 'network-owner-agent' in f and 'operation.id' in f
print('R305: review UNSUPPORTED with any Kura-owned ethernet-type profile (eth0 WAN alone, LAN, +/- DHCP/IPv6/open ports, settled); '
      'observer interfaces are not the variable; VLAN conversion PUT accepted but not applied; VLAN-only positive still pending; 5/12')
