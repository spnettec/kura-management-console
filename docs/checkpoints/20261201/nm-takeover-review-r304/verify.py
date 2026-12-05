#!/usr/bin/env python3
"""R304: takeover prerequisites are necessary for review; the in-place-upgrade hypothesis is withdrawn; R277b stays UNSUPPORTED without IPv6 NAT / second WAN."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
f = text('fresh-review.log')
assert 'yofc-gw-1' in f and 'kura-core=6.0.0+api2~git20261205025458.a04b2f5-1' in f and 'kura-networking=3.0.0~git20261205102111.729c661-297' in f
assert "network.nm.writer.handover {\"error\": \"UNSUPPORTED\"}" in f and 'kura-management-nm-observer' in f
p = text('prereqs.log')
for needle in ('sha256 f4cf113ed8c2c33f240c5be32873ed5a2b830b5bbcbf4bf04b1aafa3b8a1e500', 'initialization cb6215ed-76cc-4b6b-884e-86d5107f11ce',
               'kura restarted with ordinary profile: gwt https 302', 'Setting up kura-management-nm-observer (0.1.0~r289.017f799-1)',
               '"interfaces":["eth0"]', '"rootProvisioned": true', 'writer-root-empty',
               'network.nm.writer.handover {"result": {"preparationSource"'):
    assert needle in p, needle
g = text('osgi-gogo2.log')
for needle in ('org.eclipse.kura.api (3.0.0.20261205025427)', 'org.eclipse.kura.core.configuration (3.0.0.20261205025427)',
               'org.eclipse.kura.management.bridge (1.0.0.202612020942)', 'org.eclipse.kura.nm (2.0.0.20261205102111)'):
    assert needle in g, needle
assert 'org.eclipse.kura.management.bridge_1.0.0.202612020942 [216]' in text('osgi-gogo3.log')
w = text('osgi-writer.log'); assert 'org.eclipse.kura.nm_2.0.0.20261205102111 [225]' in w and 'org.eclipse.kura.management.bridge_1.0.0.202612020942 [216]' in w
props = text('osgi-props2.log'); assert 'external.pids' not in props.split('kura.arch')[1] and 'kura.management.ordinary.verification.enabled=true' in props
k = text('fw-keys.log'); assert "['firewall.nat', 'firewall.open.ports', 'firewall.port.forwarding', 'kura.service.pid', 'service.pid']" in k
i = text('isolate.log'); assert i.count('{"error": "UNSUPPORTED"}') == 2 and 'put-r303iso\t200' in i
s = text('isolate-step2.log'); assert 'put-r303iso\t200' in s and '{"error": "UNSUPPORTED"}' in s and 'kura-y277wan2' not in s.split('review after')[1]
r = text('restore.log'); assert 'put-r303iso\t200' in r and 'nft masquerade v4=2 v6=2' in r and 'wan2 ip4: netIPv4StatusEnabledWAN' in r
print('R304: fresh release-set gateway: review UNSUPPORTED without prerequisites, UNMANAGED (result) with them; R277b with prerequisites '
      'stays UNSUPPORTED even without IPv6 NAT and without the second WAN; bridge/revision/writer services bound; in-place-upgrade hypothesis withdrawn; 5/12')
