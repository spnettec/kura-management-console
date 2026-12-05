#!/usr/bin/env python3
"""R319: persisting IPv6 forwarding (fix direction a) lets the owned gateway recover (REBOUND); fragmented IPv6 UDP crosses the owned IPv6 NAT with a translated source."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
b = text('before-fix.log'); assert '0 1' in b and 'inactive failed' in b and '5af7e4e0-9065-4942-a0f1-66b68e5e48d1' in b
s = text('sysctl-persist.log'); assert 'net.ipv6.conf.all.forwarding = 1' in s and s.rstrip().endswith('1')
r = text('restore-after-fix.log')
for needle in ('Finished kura-networking-shared-firewall-boot.service', 'Finished kura-management-nm-firewall-boot.service', 'table ip6 nat', 'kura gwt 302', '"state":"REBOUND"', 'startup refused total: 1'):
    assert needle in r, needle
v = text('v6frag-owned.log')
for needle in ('forwarding v4/v6: 1 1', 'client return size=96', 'client return size=2440', 'server received size=2440 from 2001:db8:235:237::1',
               'wan fragment src=2001:db8:235:237::1 dst=2001:db8:235:237::77', 'offset=1448 more=0 length=1000', 'outbound fragmented datagrams with translated source: 1'):
    assert needle in v, needle
f = text('final-state.log'); assert 'net.ipv6.conf.all.forwarding = 1' in f and 'cc686627-9147-4ea3-8ada-5d8b7ad8972c' in f and 'REBOUND: 2' in f
print('R319: IPv6 forwarding persistence (fix a) -> owned recovery REBOUND; fragmented IPv6 UDP through the owned IPv6 NAT with translated source; '
      'the IPv6 owned-fragment cell closes; 5/12')
