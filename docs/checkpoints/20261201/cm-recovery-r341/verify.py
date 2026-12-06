#!/usr/bin/env python3
"""R341: group 9 policies on the release set. An empty newest snapshot boots the gateway degraded (no HTTPS, DHCP/DNS or
firewall policy) and is recovered by file; an external pid in the snapshot is harmless and retained; a contradictory value
is refused through the API but loaded unvalidated from a snapshot, and a factory instance with one is dropped silently."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
b = text('r341-baseline.log')
for needle in ('kura=active https=302 activated-y289=5 dhcp=active dns53=24 nat/open=4/1', 'networkDigest=3e931345150081a1'):
    assert needle in b, needle
w = text('r341-empty-write.log'); assert 'root children=0' in w
e = text('r341-empty-after-reboot.log')
for needle in ('kura=active https=000', 'dhcp=inactive', 'nat/open=0/0', 'networkDigest=3e931345150081a1 pids=0'):
    assert needle in e, needle
l = text('r341-empty-boot-log.txt'); assert 'KeystoreService not available. Starting without HTTPS.' in l
r = text('r341-restore-after-reboot.log')
for needle in ('kura=active https=302 activated-y289=5 dhcp=active dns53=24 nat/open=4/1', 'networkDigest=3e931345150081a1 pids=25'):
    assert needle in r, needle
assert 'hasFactory=False' in r
rb = text('r341-rollback-to-empty.log'); assert 'https=000' in rb and 'dhcp=inactive' in rb and 'nat/open=0/0' in rb
x = text('r341-external-write.log'); assert 'root children=27' in x
xa = text('r341-external-after-reboot.log')
for needle in ('https=302', 'networkDigest=3e931345150081a1 pids=25 hasExternal=False'):
    assert needle in xa, needle
xr = text('r341-external-retake.log'); assert 'hasExternal= True' in xr and 'configs= 27' in xr
g = text('r341-generic-wrong-type.log')
assert "clock.ntp.port=\"abc\" -> 500" in g and 'The operation succeeded only partially' in g
wt = text('r341-wrong-type-write.log'); assert 'clock.ntp.port entries rewritten: 1' in wt
wr = text('r341-wrong-type-readback.log'); assert "clock.ntp.port via REST: {'value': 'abc', 'type': 'STRING'}" in wr
assert 'cannot accept value abc' in wr
fw = text('r341-factory-wrong-write.log'); assert 'root children=27' in fw
fa = text('r341-factory-wrong-after-reboot.log')
for needle in ('https=302', 'networkDigest=3e931345150081a1 pids=25 hasExternal=False hasFactory=False', 'hasFactory= True', "clock.ntp.port via REST: {'value': 123, 'type': 'INTEGER'}"):
    assert needle in fa, needle
fi = text('r341-factory-instance-readback.log'); assert '{"configs":[]}' in fi
rows = [l.split('\t') for l in text('r341-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 27 and all(rc == '0' or label in ('install', 'empty-relink', 'generic-wrong-type') for label, rc in rows), rows
inv = text('r341-vm-inventory.log'); assert 'yofc-gw-14 running' in inv and inv.split('after')[1].count('yofc-') == 1
print('R341: empty active snapshot boots degraded (no HTTPS/DHCP/DNS/firewall) and recovers by file; external pid harmless and '
      'retained; contradictory value refused via API but loaded unvalidated from a snapshot; factory instance with one dropped silently; 6/12')
