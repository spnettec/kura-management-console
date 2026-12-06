#!/usr/bin/env python3
"""R346: on a fresh Ubuntu 26.04 Parallels VM with the release-tag Core and Networking and no Agent, a real NTP sample
reaches the typed clock broker, which holds exactly CAP_SYS_TIME, steps the system clock by the sample and records an
APPLIED receipt; Main itself has no CAP_SYS_TIME; the configuration is restored afterwards."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
def has(p, *needles):
    t = text(p)
    for n in needles: assert n in t, (p, n)
def lacks(p, *needles):
    t = text(p)
    for n in needles: assert n not in t, (p, n)
rb = text('r346-iso-readback.txt'); assert rb.splitlines()[0] == '2' and 'both files identical to the rendered recipe' in rb
i = text('r346-guest-identity.log')
assert 'Ubuntu 26.04.1 LTS  7.0.0-44-generic aarch64  virt=parallels' in i and 'root=2050:2 ' in i and 'boot=5aa94367-adbe-4769-ac29-93834b5592b5' in i
g = text('r346-guest-install.log')
for n in ('core.deb: OK', 'networking.deb: OK', 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1',
          'kura-networking installed 3.0.0~git20261205102111.729c661-297', 'no packages found matching kura-management-agent',
          'audit rows: 0', 'enabled', 'openjdk version "21.0.13.1"'):
    assert n in g, n
b = text('r346-guest-baseline.log')
for n in ('virt=parallels', '/dev/rtc0', 'CapabilityBoundingSet=CAP_SYS_TIME', 'AmbientCapabilities=CAP_SYS_TIME', 'NoNewPrivileges=yes',
          'User=kura-clock', 'setpriv --no-new-privs', 'Main pid=11123 CapEff=0000000000000400 NoNewPrivs=1', 'cfg-get-before\t200'):
    assert n in b, n
c = text('r346-guest-clock.log')
for n in ('root clock_settime rc 0 errno 0', "'clock.ntp.host': {'type': 'STRING', 'value': '127.0.0.1'}", 'cfg-put-clock2\t200', 'cfg-get-after-clock2\t200',
          'step=2.990', 'Clock update. Offset: 3000', 'CapEff:\t0000000002000000', 'CapBnd:\t0000000002000000', 'CapAmb:\t0000000002000000',
          'NoNewPrivs:\t1', 'Uid:\t993\t993\t993\t993'):
    assert n in c, n
lacks('r346-guest-clock.log', 'Clock sample was not applied')
r = text('r346-guest-broker-records.log')
for n in ('"correctionMillis":3000', 'commit-intent.json', 'prepared-context.json', '"bootId":"5aa94367-adbe-4769-ac29-93834b5592b5"',
          '"state":"APPLIED"', '"errno":0', '"reason":"CLOCK_SET_RETURNED"', 'Uid:\t993\t993\t993\t993', 'CapEff:\t0000000002000000',
          'Main caps\nCapEff:\t0000000000000400 CapBnd:\t0000000000000400 NoNewPrivs:\t1'):
    assert n in r, n
has('r346-guest-restore.log', 'cfg-put-restore\t200', 'cfg-get-after-restore\t200', 'enabled after restore: False host: 127.0.0.1', 'audit-end')
f = text('r346-guest-final.log')
for n in ('kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'no packages found matching kura-management-agent', 'audit rows: 0',
          'same-as-first=yes', 'active active active inactive'):
    assert n in f, n
assert f.split('same-as-first=yes')[1].splitlines()[1] == '0', f[-300:]
rows = [l.split('\t') for l in text('r346-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 18 and [l for l, rc in rows if rc != '0'] == ['guest-identity'], rows
first = [l.split('\t') for l in text('r346-attempt1-exit-codes.tsv').splitlines() if l.strip()]
assert len(first) == 11 and all(rc == '0' for l, rc in first), first
assert 'non-zero data' in text('r346-attempt1-stale-remaster-32.log')
for l in ('guest-install', 'guest-baseline', 'guest-clock', 'guest-broker-records', 'guest-restore', 'guest-final', 'parallels-remaster',
          'parallels-remaster-sha', 'parallels-detach', 'parallels-disk-bootorder', 'parallels-disk-start'):
    assert [l, '0'] in rows, l
inv = text('r346-vm-inventory.log'); before, after = inv.split('after-delete')
assert 'YOFC Clock Broker ARM64 R346 20261206' in before and 'R346' not in after
assert after.count('stopped') == 2 and 'Ubuntu 26.04 ARM64' in after and 'Windows 11' in after
p = text('r346-host-key-pinned.txt'); assert p.startswith('256 SHA256:') and 'pinned on first contact' in p
print('R346: clock broker positive proof on Parallels Ubuntu 26.04 with the release-tag Core and no Agent: real NTP sample -> '
      'typed broker with exactly CAP_SYS_TIME -> system clock stepped 2.990 s -> APPLIED receipt; Main has no CAP_SYS_TIME; '
      'restored; 6/12')
