#!/usr/bin/env python3
"""R302: the R277b dual-WAN dual-stack gateway upgraded in place to the v2026.12.0-yofc set; failover and cold boot verified."""
import os, re
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
u = text('upgrade.log')
assert 'Networking package is not in a settled state' in text('dpkg-errors.log') and 'Explicitly stop the selected original agent' in text('dpkg-errors.log')
assert 'installed kura-networking 3.0.0~git20261205102111.729c661-297' in u and 'audit-clean' in u
c = text('upgrade-core.log')
assert 'dpkg core rc=0' in c and 'CONFIGURED upgrade' in text('dpkg-errors.log').replace('\n',' ') or 'CONFIGURED upgrade' in text('vm/dpkg-core.out')
assert 'installed kura-core 6.0.0+api2~git20261205025458.a04b2f5-1' in c and 'audit-clean' in c
assert 'Retained native profile requires original upgrade/removal maintenance' in text('upgrade-agent.log')
a = text('agent-retained-upgrade.log')
for needle in ('upgrade 0.1.0~r275.9f54d9e-1 -> 0.1.0~r289.017f799-1', 'package sha256 8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a',
               'Maintenance prepared 2ef4bb85-8b06-4bb9-ad8a-52223b45f6a4', 'dpkg rc=0', 'Maintenance APPLIED unitStarted False',
               'installed kura-management-agent 0.1.0~r289.017f799-1', 'gwt https 302'):
    assert needle in a, needle
s = text('start-kura.log')
assert 'gwt https 302 after start' in s and 'main pid' in s and 'uid 999 nnp 1 caps 0000000000000400' in s
p = text('policy-after-core.log')
assert p.count('masquerade') >= 4 and '"wan": "wan1", "family": 4' in p and '"wan": "wan1", "family": 6' in p and '"wan": "wan2", "packets": 0' in p
v = text('probe-release-primary.log')
assert 'kura-core=6.0.0+api2~git20261205025458.a04b2f5-1' in v and 'kura-networking=3.0.0~git20261205102111.729c661-297' in v and 'kura-management-agent=0.1.0~r289.017f799-1' in v
assert v.count('echoed": true') == 2 and '"wan": "wan2", "packets": 0' in v
b = text('failover-backup.log')
assert '"dev": "y277wan2"' in b and '"source": "198.51.100.65"' in b and '"source": "2001:db8:275:3::1"' in b and '"wan": "wan1", "packets": 0' in b and 'rollbacks=0' in b
r = text('primary-restore2.log')
assert 'b56ae650' in text('primary-restore.log') and '"source": "198.51.100.1"' in r and '"source": "2001:db8:275:2::1"' in r and '"wan": "wan2", "packets": 0' in r
o = text('boot-observe.log')
assert 'boot e1a3aa69-6a08-461c-9dd2-162180ad3266' in o and 'Root 1048743:257' in o and 'pinned 1048743:257' in o
assert 'kura links present: 0' in o and 'ownership refusals this boot: 0' in o and 'forwarding=1/1' in o
k = text('probe-cold.log')
assert k.count('echoed": true') == 2 and 'refusals=0' in k and 'kura-y277wan2-connection:y277wan2:activated' in k
f = text('final-state.log')
assert 'masq v4=2 v6=2' in f and re.search(r'\n3\n', f) and re.search(r'\n0\n', f) and 'active active active active' in f
print('R302: R277b upgraded in place to the v2026.12.0-yofc set through the product fences (settled Networking, explicit stop, '
      'retained Agent maintenance APPLIED); primary/backup/restore dual-stack echo and a cold boot with 0 refusals; 5/12')
