#!/usr/bin/env python3
"""R343: boundary gate on the release tag. Kura installs, runs, applies its network configuration and cold boots
without the Agent or the management console; the Agent installed afterwards initialises, authorises and reports
kuraAvailable with the network configuration untouched."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
i = text('gw16-standalone-then-agent-standalone-install.log')
for needle in ('agent references in the five packages: 0', 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1',
               'kura-networking installed 3.0.0~git20261205102111.729c661-297', 'audit rows: 0', 'https=302', 'ActiveState=active'):
    assert needle in i, needle
assert 'dpkg-query: no packages found matching kura-management-agent' in i
e = text('gw16-standalone-then-agent-configured-effect.log')
for needle in ('y289wan-connection:y289wan:activated', 'y289lan4-connection:y289lan4:activated', 'dhcp=active', 'dns53=24', 'masq=4', 'open67=1', 'y289edit 203.0.113.1 lan4 192.0.2.1 dhcp True'):
    assert needle in e, needle
c = text('gw17-standalone-cold-boot-cold-boot.log')
for needle in ('new-boot', 'MainPID=1153 Result=success ActiveState=active', 'https=302', 'inactive'):
    assert needle in c, needle
ce = text('gw17-standalone-cold-boot-cold-effect-settled.log')
for needle in ('y289wan-connection:y289wan:activated', 'dhcp=active', 'masq=4', 'open67=1', 'y289edit 203.0.113.1 lan4 192.0.2.1 dhcp True'):
    assert needle in ce, needle
d = text('gw17-standalone-cold-boot-dns-and-errors.txt')
assert '192.0.2.1:53' in d and '[2001:db8:235::1]:53' in d and 'listening on IPv4 interface y289lan4, 192.0.2.1#53' in d
f = text('gw17-standalone-cold-boot-final-state.log')
assert 'https=302' in f and 'audit rows: 0' in f and 'kura-management-agent' not in f
a = text('gw16-standalone-then-agent-agent-later.log')
for needle in ('initialize rc=0', 'authorize-kura-peer rc=0', 'authorize-enrollment-reader rc=0', 'authorize-kura-remote-switch rc=0',
               'after: https=302 kura=active agent=active', '"agentAvailable": true, "kuraAvailable": true',
               '"connectionState": "UNBOUND", "enabled": false', 'audit rows: 0'):
    assert needle in a, needle
ae = text('gw16-standalone-then-agent-after-agent-effect.log')
for needle in ('dhcp=active named=active dns53=24 masq=4 open67=1', 'y289edit 203.0.113.1 lan4 192.0.2.1 dhcp True', '/etc/kura/*-owner-agent'):
    assert needle in ae, needle
rows = [l.split('\t') for l in text('exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 30 and all(rc == '0' or label.endswith(('before-any-lan', 'agent-later')) for label, rc in rows), rows
for v, vm in (('gw16-standalone-then-agent-vm-inventory.log', 'yofc-gw-16'), ('gw17-standalone-cold-boot-vm-inventory.log', 'yofc-gw-17')):
    t = text(v); assert vm in t and vm not in t.split('after')[1], v
assert 'kuraAvailable' in text('parked-core-write-validator.patch') or 'ConfigurationWriteValidator' in text('parked-core-write-validator.patch')
print('R343: on the release tag Kura installs, runs, applies its network configuration and cold boots without the Agent or '
      'the console; the Agent installed afterwards initialises and reports kuraAvailable with the network untouched; 6/12')
