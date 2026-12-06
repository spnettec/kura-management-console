#!/usr/bin/env python3
"""R345: on a Kura running without the Agent, the newest snapshot with the correct structure decides the policy for
missing properties (defaults), a declared but absent interface (created), an external pid (kept), a factory instance
with a contradictory value (created, value stored) and unreadable snapshots (.bad, fall back to the previous one)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
def has(p, *needles):
    t = text(p)
    for n in needles: assert n in t, (p, n)
f = text('r345-final-state.log')
assert 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1' in f and 'kura-networking installed 3.0.0~git20261205102111.729c661-297' in f
assert 'no packages found matching kura-management-agent' in f and 'audit rows: 0' in f
b = text('r345-baseline.log'); assert '[baseline] kura=active https=302 activated-y289=5 dhcp=active masq=4' in b and 'pids=25' in b
has('r345-missing-write.log', 'clock properties removed: 8')
has('r345-missing-boot.log', '[missing-boot] kura=active https=302', "'clock.ntp.host': {'value': '0.pool.ntp.org'", "'clock.ntp.port': {'value': 123, 'type': 'INTEGER'}", "'clock.provider': {'value': 'java-ntp'")
has('r345-missing-after-relink.log', 'activated-y289=5 dhcp=active masq=4', 'pids=25')
has('r345-factory-boot.log', 'kura=active https=302', 'pids=26 hasExternal=False hasFactoryInstance=True')
has('r345-factory-after-relink.log', 'factory instance r345-f: {', "'client-id': {'value': 'r345-partial', 'type': 'STRING'}")
d = text('r345-factorywrong-detail.txt')
assert "'keep-alive': ('abc', 'STRING')" in d and 'Creating configuration with pid: r345-f and factory pid' in d and 'Registering New Factory ConfigurableComponent - r345-f....Done' in d
has('r345-factorywrong-boot.log', 'kura=active https=302', 'pids=26')
has('r345-fwempty-write.log', "firewall properties removed: ['firewall.open.ports', 'firewall.port.forwarding', 'firewall.nat']")
fe = text('r345-fwempty-after-relink.log'); assert 'https=302' in fe and 'masq=2' in fe and 'inputKura=5' in fe and 'ports: dport 22 dport 443' in fe
has('r345-external-write.log', '(external); configurations=27')
has('r345-external-boot.log', 'kura=active https=302', 'pids=25 hasExternal=False')
has('r345-external-after-relink.log', 'activated-y289=5 dhcp=active masq=4', 'loaded snapshot: from: 1796564368349', 'hasExternal= True', 'input-kura: 6 dport 67 dport 53 dport 53')
has('r345-ghost-write.log', 'nm profiles for y289ghost before: 0 link: 0', "net.interfaces before: 'y289vlan,y289edit,y289wan2,y289lan4,y289wan'", '(ghost); configurations=27')
gs = text('r345-ghost-snapshot.txt')
for needle in ('snapshot_1796564773799.xml configurations= 27', 'net.interfaces String', "['y289vlan,y289edit,y289wan2,y289lan4,y289wan,y289ghost']",
               'net.interface.y289ghost.config.vlan.parent String', "['y289trunk4']", 'net.interface.y289ghost.config.vlan.id Integer', "['240']",
               'net.interface.y289ghost.config.ip4.address String', "['203.0.113.129']", "firewall.open.ports String ['67,udp,0.0.0.0/0,y289lan4,,,,#;53,udp,192.0.2.0/24,y289lan4,,,,#;53,tcp,192.0.2.0/24,y289lan4,,,,#']"):
    assert needle in gs, needle
has('r345-ghost-boot.log', '[ghost-boot] kura=active https=302', 'hasGhostProfile=1')
g = text('r345-ghost-after-relink.log')
assert 'activated-y289=6 dhcp=active masq=4' in g and 'loaded snapshot: from: 1796564773799' in g and 'input-kura ACCEPT rules: 6 ports: dport 67 dport 53 dport 53' in g
assert 'hasGhostProfile=1' in g and 'bad snapshots: 2' in g
has('r345-ghost-fixture1-ghost-after-relink.log', 'loaded snapshot: from: 1796563997715', 'bad snapshots: 2')
s = text('r345-bad-snapshot-log.txt')
assert s.count('error snapshot config file') == 2 and s.count('rename to .bad') == 2 and 'Error decoding value.' in s
assert 'Loading init configurations from: 1796563522763' in s and 'Loading init configurations from: 1796563997715' in s
assert s.count('net.interface.y289ghost.config.vlan.id Integer [None]') == 2 and 'Settings iface "y289ghost":NM_DEVICE_TYPE_VLAN' in s
rows = [l.split('\t') for l in text('r345-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 41, len(rows)
assert {l for l, rc in rows if rc != '0'} == {'factory-relink', 'fwempty-relink', 'ghost-relink', 'bad-snapshot-handling'}, rows
for l in ('missing-write', 'missing-boot', 'missing-after-relink', 'factory-write', 'factory-boot', 'factory-after-relink', 'factorywrong-write', 'factorywrong-boot',
          'factorywrong-after-relink', 'fwempty-write', 'fwempty-boot', 'fwempty-after-relink', 'external-write', 'external-boot', 'external-after-relink',
          'ghost-write', 'ghost-boot', 'ghost-after-relink', 'final-state', 'standalone-install', 'lan-fixture', 'baseline'):
    assert [l, '0'] in rows, l
inv = text('r345-vm-inventory.log'); before, after = inv.split('after')
assert '"name": "yofc-gw-19"' in before and '"name": "yofc-gw-19"' not in after and '"name": "yofc-publication-r21-20261201"' in after
print('R345: on a Kura without the Agent the newest snapshot (correct structure) gives defaults for missing properties, '
      'creates a declared but absent interface, keeps an external pid, creates a factory instance with a contradictory value '
      'stored as is, falls back past an unreadable snapshot; R341 corrected on two rows; 6/12')
