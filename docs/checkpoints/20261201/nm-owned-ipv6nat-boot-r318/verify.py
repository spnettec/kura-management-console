#!/usr/bin/env python3
"""R318: an owned gateway with IPv6 NAT fails its owned cold boot (IPv6 forwarding 0 at boot -> shared baseline FORBIDDEN -> restore CONFLICT -> Core refused)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
c = text('commission.log'); assert "Operation cc686627-9147-4ea3-8ada-5d8b7ad8972c" in c and "(175, 0) (175, 132)" in c and "Confirmed policy, inode, SHA" in c
h = text('handover.log'); assert "'STARTUP_VERIFIED'" in h and "'state': 'COMMITTED', 'operationId': 'cc686627-9147-4ea3-8ada-5d8b7ad8972c'" in h
p = text('prepare-cold-2.log'); assert 'enabled enabled enabled enabled' in p and 'Staged next boot' in p
o = text('cold-observe.log'); assert 'new-boot' in o and 'refused=1' in o and 'REBOUND' not in o and 'ActiveState=failed' in o
r = text('refuse-why.log'); assert 'independently restored shared firewall declarations differ from the original baseline' in r and 'Core cold boot requires original firewall restore and rebind' in r and 'Core native NM startup refused' in r
d = text('conflict-detail.log'); assert 'FORBIDDEN: requested address family forwarding is not enabled by the system owner' in d and 'kura-networking-shared-firewall-boot.service' in d
b = open(os.path.join(here, 'evidence/control/baseline-request.json')).read(); assert 'firewall.ipv6.nat' in b and '2001:db8:235:237::77/128' in b
print('R318: owned gateway with IPv6 NAT -> takeover COMMITTED, but owned cold boot refused: shared firewall baseline FORBIDDEN (IPv6 forwarding 0 at boot), '
      'restore CONFLICT, Core refused; defect candidate; 5/12')
