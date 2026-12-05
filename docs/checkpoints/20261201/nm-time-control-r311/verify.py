#!/usr/bin/env python3
"""R311: with Kura idling ~6 min before the fixture, the R309 chain still passes (idle time excluded)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
i = text('idle-state.log'); assert i.count('snapshots=1') == 3 and '00:35:05' in i and '00:40:05' in i
c = text('commission.log')
for needle in ("Operation 086c1e0b-06d8-49dd-b2c8-0620042bf681", "Once-only export prepared and original readback matched", "'markerPairVerified': True",
               "Live nft rules before/after and original replacement comments: (163, 0) (163, 120)", "initialize {", "Confirmed policy, inode, SHA"):
    assert needle in c, needle
f = text('final-state.log'); assert 'active active active active active' in f and 'network-owner-agent' in f and 'firewall-owner-agent' in f
print('R311: Kura idle ~6 min before the fixture -> commission still passes (UNMANAGED -> FENCED -> APPLIED -> initialize COMMITTED); idle time excluded; 5/12')
