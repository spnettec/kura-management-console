#!/usr/bin/env python3
"""R317: fresh dual-WAN gateway taken over on the release set (COMMITTED), owned cold boot REBOUND, primary -> backup -> primary UDP echo verified."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
c = text('commission.log')
for needle in ("Operation f15be64e-dc42-492c-8043-1b6e98a0cc9b", "'markerPairVerified': True", "(172, 0) (172, 129)", "initialize {", "Confirmed policy, inode, SHA"):
    assert needle in c, needle
h = text('handover.log'); assert "'STARTUP_VERIFIED'" in h and "'state': 'COMMITTED', 'operationId': 'f15be64e-dc42-492c-8043-1b6e98a0cc9b'" in h
u = text('unprepared-boot.log'); assert 'refused=1' in u
p = text('prepare-cold-2.log'); assert 'enabled enabled enabled enabled' in p and 'Staged next boot with committed operation f15be64e' in p
o = text('cold-observe.log'); assert '"state":"REBOUND"' in o and 'refused=0 handover-refused=0' in o and 'kura-y289wan2-connection:y289wan2:activated' in o
a = text('dualwan-primary-ok.log'); assert '"source": "198.51.100.1", "echoed": true' in a and '"label": "primary-1", "via": "wan1", "echoVerified": true' in a
b = text('dualwan-backup-ok.log'); assert '"source": "198.51.100.65", "echoed": true' in b and '"label": "backup-3", "via": "wan2", "echoVerified": true' in b and 'rollbacks/rejects: 0' in b
f = text('dualwan-final.log')
for needle in ('"label": "primary-4", "via": "wan1", "echoVerified": true', 'nft masq: 4', 'refused=0 rollbacks=0'):
    assert needle in f, needle
r = text('forward-rules.log'); assert r.count('y289wan2') == 4
s = text('final-state.log'); assert 'network-owner-agent' in s and 'firewall-owner-agent' in s and 'f15be64e-dc42-492c-8043-1b6e98a0cc9b' in s
print('R317: fresh dual-WAN gateway -> takeover COMMITTED, owned cold boot REBOUND; owned primary -> backup -> primary UDP echo with translated sources; '
      '0 rollbacks/refusals; 5/12')
