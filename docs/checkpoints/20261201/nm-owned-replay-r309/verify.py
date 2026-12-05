#!/usr/bin/env python3
"""R309: the R297 script chain replayed on the v2026.12.0-yofc set in a fresh VM: commission COMMITTED, handover COMMITTED, owned cold boot REBOUND, DHCP/DNS packets."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
assert '== install done ==' in text('install.log')
c = text('commission.log')
for needle in ("Operation 11355a00-99ee-4420-8e74-d8df9b40ef68", "Once-only export prepared and original readback matched", "'state': 'FENCED', 'markerPairVerified': True",
               "'nativeTransfer': {'batchSha256'", "Live nft rules before/after and original replacement comments: (163, 0) (163, 120)", "'initialization'", "Confirmed policy, inode, SHA"):
    assert needle in c, needle
h = text('handover.log')
for needle in ("'STARTUP_VERIFIED'", "'state': 'COMMITTED'", "Committed ownership and actual broker binding checked", "15981 -> 23955", "Original listener PIDs while Core Main is stopped"):
    assert needle in h, needle
u = text('unprepared-boot.log'); assert 'refused=1' in u and 'REBOUND' not in u
p = text('prepare-cold-3.log'); assert 'enabled enabled enabled enabled' in p and 'Staged next boot with committed operation 11355a00-99ee-4420-8e74-d8df9b40ef68' in p
o = text('cold-observe.log'); assert '"state":"REBOUND"' in o and 'refused=0 handover-refused=0' in o and 'same-root' in o and o.count(':activated') >= 4
s = text('service-packets.log'); assert s.count('from 198.51.100.1') == 4 and 'nameserver 198.51.100.2' in s
print('R309: R297 chain replayed on the release set in a fresh VM: review UNMANAGED -> native APPLIED -> initialize COMMITTED -> startup COMMITTED; '
      'unprepared boot refused once; prepared owned cold boot REBOUND with 0 refusals; DHCP/DNS packets pass; 5/12')
