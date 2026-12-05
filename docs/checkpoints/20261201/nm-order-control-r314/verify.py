#!/usr/bin/env python3
"""R314: gw-* ordering (config first, observer/writer root afterwards) still passes; v6+DHCP+NAT on one LAN and NM dns/rc-manager change do not flip it."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
assert '== install done ==' in text('install.log') and 'TOTALS' in text('companion-install.log')
r = text('review-order2.log'); assert '{"result": {"preparationSource"' in r
v = text('add-v6.log'); assert 'put-r314v6' in v and '2001:db8:236::1/64' in v and '{"result": {"preparationSource"' in v
n = text('review-nmconf.log'); assert '0.250.250.200' in n and '{"result": {"preparationSource"' in n
print('R314: gw-* ordering passes; v6+DHCP+NAT on one LAN and NM dns/rc-manager removal keep the review passing; 5/12')
