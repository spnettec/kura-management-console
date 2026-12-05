#!/usr/bin/env python3
"""R316: R277b after relink + Kura restart -> CONFLICT (no longer UNSUPPORTED); clearing IPv6 NAT, the second WAN and all NAT keeps CONFLICT; restored."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
k = text('kura-restart.log'); assert 'gwt 302 services active,active,active' in k and '{"error": "CONFLICT"}' in k and "'enabled': False, 'bound': False" in k
for n in ('ipv6nat-off','wan2-off','nat-off'):
    t = text(n+'.log'); assert 'put-r303iso' in t and '{"error": "CONFLICT"}' in t, n
w = text('wan2-off.log'); assert 'kura-y277wan2' not in w
n = text('nat-off.log'); assert '\n0\n' in n
r = text('restore2.log'); assert 'put-r303iso' in r and 'masq v4=2 v6=2 profiles=3' in r and 'network-owner-agent' in r
print('R316: R277b dual-WAN gateway -> CONFLICT after the Kura-restart rule; not due to IPv6 NAT / second WAN / NAT rules; config restored; 5/12')
