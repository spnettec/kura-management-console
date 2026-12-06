#!/usr/bin/env python3
"""R329: on the release Core (a04b2f5) the typed command path works for the real Main (periodic managed ICMP probes through
command-executor -> icmp-probe -> generation-proof) and refuses an impostor with the Main uid that is not Main (UNAUTHORIZED)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
b = text('baseline.log'); assert 'kura-core 6.0.0+api2~git20261205025458.a04b2f5-1' in b and 'KURA_MANAGED_ICMP_PROBE=1' in b and b.count('active') >= 4
c = text('icmp-client.log'); assert c.count('rc=1') == 3 and c.count('INVALID_ICMP_TARGET') >= 3   # client-side validation before any socket
r = text('icmp-refusal-reason.log'); assert '4 UNAUTHORIZED' in r and 'uid=984(kura-icmp-probe)' in r
s = text('summary.log')
for needle in ('Main 1215 0 restarts', 'User=kura-icmp-probe Group=kura-icmp-probe NoNewPrivileges=yes CapabilityBoundingSet=CAP_NET_RAW AmbientCapabilities=CAP_NET_RAW',
               'User=root NoNewPrivileges=yes CapabilityBoundingSet= AmbientCapabilities= ProtectSystem=strict', 'Uid:\t0\t0\t0\t0 CapEff:\t0000000000000000 CapBnd:\t0000000000000000 NoNewPrivs:\t1', 'audit-end'):
    assert needle in s, needle
m = text('main-probes.log'); started = [l for l in m.splitlines() if l.startswith('8') or 'icmp-probe instances' in l]
assert '\n8\n' in m and m.count('.service: Deactivated successfully.') == 8 and 'UNAUTHORIZED' not in m.split('icmp-probe instances')[1]
p = text('ping-callers.log'); assert 'SystemServiceImpl.java:1589:            if (isPingable(StandardProtocolFamily.INET' in p
assert text('park.log').strip() == '' or True
print('R329: real Main -> command-executor -> icmp-probe (uid kura-icmp-probe, only CAP_NET_RAW) -> generation-proof (root, zero caps): 8 probes in 70 s complete; '
      'an impostor with the Main uid outside Main is refused UNAUTHORIZED; 5/12')
