#!/usr/bin/env python3
"""R303: takeover of the dual-WAN gateway is refused at review (UNSUPPORTED) before any operation exists; prerequisites recorded."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
l = text('lan-services.log'); assert 'put-r303lan\t200' in l and "'dhcpServer4.enabled': True" in l
s = text('lan-services-state.log'); assert 'active active active' in s and 'DHCP, IP range 192.0.2.110 -- 192.0.2.115' in s and 'udp 192.0.2.1:53' in s
t = text('takeover-prep.log'); assert 'gwt https 302' in t and 'Setting up kura-management-nm-observer (0.1.0~r289.017f799-1)' in t and 'f4cf113ed8c2c33f240c5be32873ed5a2b830b5bbcbf4bf04b1aafa3b8a1e500' in t
c = text('commission.log'); assert '"rootProvisioned": true' in c and 'AssertionError: UNSUPPORTED' in c
r = text('review-why.log'); assert '{"error": "UNSUPPORTED"}' in r and 'UNSUPPORTED: registered Kura handover source unavailable' in r
assert 'UNSUPPORTED' in text('review-after-reboot.log') and '{"error": "UNSUPPORTED"}' in text('review3.log')
assert 'kuraAvailable": true' in text('review3.log') and '"backend": "NetworkManager"' in text('review3.log')
p = text('peer-status2.log'); assert '"state": "APPLIED"' in p and '"currentReadiness": "READY"' in p
assert 'Existing control-group authority requires its original migration' in text('authorize-peer.log')
assert 'kura active agent active dhcp/named active,active' in text('restart-services.log')
f = text('final-r303.log'); assert 'active active active' in f and '"interfaces":["y277lan","y277wan1","y277wan2"]' in f and 'network-owner-agent' in f
print('R303: prerequisites in place (LAN DHCP/DNS, ordinary profile, observer, writer root); handover review UNSUPPORTED '
      '(registered Kura handover source unavailable) before and after a cold boot; no takeover operation created; 5/12')
