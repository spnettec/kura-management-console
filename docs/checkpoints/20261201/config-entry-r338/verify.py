#!/usr/bin/env python3
"""R338: the generic Core configuration REST accepts values the network REST rejects before writing: an out-of-range
prefix, an unknown status name and a malformed NAT row all return 200 and take effect (config/NM drift, NAT rules
replaced by nothing, snapshot pollution surviving a real reboot)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
b = text('r338-before.log')
assert 'y289edit ip4 203.0.113.1/24 status netIPv4StatusEnabledLAN' in b and 'nat=116 open=98 | kernel masq=4' in b
p = text('r338-prefix33.log')
assert 'generic REST PUT fresh (NetworkConfigurationService: net.interface.y289edit.config.ip4.prefix) -> 200' in p
assert 'y289edit ip4 203.0.113.1/33 status netIPv4StatusEnabledLAN | nmcli profile 203.0.113.1/24' in p
k = text('r338-snapshot-state.log'); assert "Invalid IPv4 address prefix '33'" in k
v = text('r338-validated-roundtrip.log'); assert '-> 400 {"message":"Malformed network value' in v
c = text('r338-correct-status.log'); assert '-> 200' in c and 'y289edit ip4 203.0.113.1/24' in c
bs = text('r338-bogus-status.log')
assert 'ip4.status) -> 200' in bs and 'status netIPv4StatusBogus' in bs
rs = text('r338-restore-status.log'); assert 'status netIPv4StatusEnabledLAN' in rs
n = text('r338-bad-nat.log'); assert 'firewall.nat) -> 200' in n
ns = text('r338-bad-nat-state.log'); assert 'nat=0 open=98 | kernel masq=2' in ns
rn = text('r338-restore-nat.log'); assert '-> 200' in rn and 'nat=116 open=98 | kernel masq=4' in rn
pl = text('r338-pollute.log'); assert '-> 200' in pl and '203.0.113.1/33' in pl
a = text('r338-after-reboot.log'); assert 'y289edit ip4 203.0.113.1/33 status netIPv4StatusEnabledLAN | nmcli profile 203.0.113.1/24' in a
f = text('r338-final-state.log'); assert 'kura-networking installed 3.0.0~git20261205102111.729c661-297' in f and 'audit-clean' in f
rows = [l.split('\t') for l in text('r338-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 24 and all(rc == '0' or label in ('install', 'bad-nat') for label, rc in rows), rows
inv = text('r338-vm-inventory.log'); assert 'yofc-gw-13 running' in inv and inv.split('after')[1].count('yofc-') == 1
print('R338: generic Core config REST accepts prefix 33 / unknown status / malformed NAT with 200 and real effects '
      '(config/NM drift, explicit NAT lost, snapshot pollution across reboot) where the network REST rejects them; 6/12')
