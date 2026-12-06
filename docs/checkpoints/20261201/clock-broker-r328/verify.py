#!/usr/bin/env python3
"""R328: on the release Core (a04b2f5) in an OrbStack guest, a real ClockService NTP sample reaches the typed clock
broker, which runs with exactly CAP_SYS_TIME and fails closed when the guest kernel refuses clock_settime (EPERM)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
b = text('baseline.log'); assert 'kura-core 6.0.0+api2~git20261205025458.a04b2f5-1' in b and "cannot access '/dev/rtc0'" in b and 'ActiveState=active SubState=listening' in b and 'CapBnd:\t000001ffffffffff' in b
a = text('apply.log'); assert 'cfg-put-clock2\t200' in a
d = text('broker-detail.log')
for needle in ('CapEff:\t0000000002000000', 'CapAmb:\t0000000002000000', 'NoNewPrivs:\t1', 'CapabilityBoundingSet=cap_sys_time AmbientCapabilities=cap_sys_time',
               '"action":"adjust-realtime"', '"correctionMillis":3000', '"state":"FAILED"', '"reason":"OS_ERROR"', '"errno":1',
               'root clock_settime rc -1 errno 1', '7.2.12-orbstack', 'lxc', 'Clock update. Offset: 3000', 'Clock sample was not applied; preserve the original broker decision'):
    assert needle in d, needle
assert d.index('Clock update. Offset: 3000') < d.index('Clock sample was not applied')
r = text('restore.log'); assert 'cfg-put-clock2\t200' in r and 'enabled after restore: False' in r and 'active active' in r and 'audit-end' in r
rows = [l.split('\t') for l in text('exit-codes.tsv').splitlines() if l.strip()]
applies = [rc for label, rc in rows if label == 'apply']
assert applies[-1] == '0' and applies.count('1') == 3, applies  # three fixture iterations (400 body shapes, NameError) precede the accepted update
assert all(rc == '0' for label, rc in rows if label != 'apply'), rows
print('R328: ClockService sample (offset 3000 ms) -> typed clock broker (exactly CAP_SYS_TIME, NNP) -> kernel refuses clock_settime in an OrbStack guest -> '
      'broker FAILED/OS_ERROR receipt, Kura preserves the decision, clock unchanged; positive adjust needs a Parallels VM; 5/12')
