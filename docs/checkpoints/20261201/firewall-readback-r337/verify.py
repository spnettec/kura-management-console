#!/usr/bin/env python3
"""R337: the v4 firewall read-back stays at the previous rules for about 0.5-1 s after a PUT returned (async Config
Admin -> DS delivery); a write-back of such a read reverts the submitted rules with 200. A component-side change
(b915faf, read back the last updated() configuration) did not close the window and was withdrawn."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
r = text('r337-read-backs.log')
first = [l for l in r.splitlines() if l.startswith('read-before.json')][0]
assert 'ports 2 False False False nat-rules' in first, first
cold = [l for l in r.splitlines() if l.startswith('read-cold.json')][0]
assert 'ports 5 True True False' in cold, cold      # the GET right after PUT d lacks 8081
s = text('r337-settled.log'); assert 'kernel 5353=0 8080=0 67=1' in s and 'GET v4 open.ports=67,udp' in s
sn = text('r337-snapshots-before-big.log')
assert 'snapshot_1796547594493.xml 67rules=19' in sn and 'snapshot_1796547918322' not in sn
w = text('r337-window-d.log')
assert 'PUT d -> 200' in w and 'last snapshot snapshot_1796547918322.xml: 67=True 5353=True 8080=True 8081=True' in w
b = text('r337-after-reboot.log'); assert 'kernel 5353=1 8080=1 67=1 masq=4' in b and 'active' in b
v = text('r337-revert-writeback.log')
for needle in ('before: 8082=0', 'PUT e -> 200', 'has the new port: False', 'unset prefixes dropped) -> 200', '12 s later: 8082=0', '8082=False'):
    assert needle in v, needle
# the tried component-side change: unit tests prove it does what it says, the live A/B shows it does not close the window
t = text('r337-tried-commit-b915faf.patch')
assert 'getReadBackProperties' in t and 'readBackReturnsTheSubmittedConfigurationWhileTheKernelStillShowsThePreviousOne' in t
assert 'Tests run: 12, Failures: 0, Errors: 0' in text('r337-bundle-tests.log')
x = text('r337-bundle-tests-without-fix.log'); assert 'Tests run: 12, Failures: 2' in x and 'BUILD FAILURE' in x
bl = text('r337-build.log'); assert 'BUILD SUCCESS' in bl
import re
tot = [tuple(map(int, m)) for m in re.findall(r'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+), Time elapsed', bl)]
assert len(tot) == 165 and sum(z[0] for z in tot) == 2300 and sum(z[1] + z[2] for z in tot) == 0
for n, needle in (('r337-upgrade-networking-run.log', 'after: 3.0.0~git20261206090114.b915faf-337'), ('r337-fixed-revert-writeback.log', 'has the new port: False'),
                  ('r337-downgrade-to-release.log', 'downgrading kura-networking'), ('r337-release-measure.log', 'first GET showing the new port after 1.086s (GET #2)'),
                  ('r337-upgrade-to-fixed-again.log', 'after: 3.0.0~git20261206090114.b915faf-337'), ('r337-fixed-measure.log', 'first GET showing the new port after 0.804s (GET #2)'),
                  ('r337-window-measure-d.log', 'after 0.518s (GET #1)'), ('r337-window-measure-f.log', 'after 0.727s (GET #2)')):
    assert needle in text(n), (n, needle)
f = text('r337-final-state.log'); assert 'kura-networking installed 3.0.0~git20261206090114.b915faf-337' in f and 'audit-clean' in f
rows = [l.split('\t') for l in text('r337-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 27 and all(rc == '0' or label == 'install' for label, rc in rows), rows
inv = text('r337-vm-inventory.log'); assert 'yofc-gw-12 running' in inv and inv.split('after')[1].count('yofc-') == 1
print('R337: firewall read-back window after a PUT is ~0.5-1 s (async CM->DS delivery); a write-back in it reverts the submitted '
      'rules with 200; snapshots and real reboot keep applied rules; component-side b915faf withdrawn (no A/B difference); 6/12')
