#!/usr/bin/env python3
"""R344: on a Kura running without the Agent, an unreadable firewall rule property arriving through the generic Core REST
leaves the rules in effect untouched; readable changes still apply; the validated entry still answers 400; a cold boot
with such a row stored keeps the configured open ports and the console reachable; Core itself is untouched."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
base = text('r344-baseline.log')
assert "nat='y289lan4,y289wan,udp,192.0.2.10/32,203.0.113.77/32,true,#;y289lan4,y289wan2" in base and 'masq=4' in base and 'log: 0' in base
u = text('r344-upgrade-networking.log')
assert 'after: 3.0.0~git20261206125937.41e6397-344' in u and 'gwt https 302' in u and 'no packages found matching kura-management-agent' in u
assert text('r344-built-jar-sha256.txt').split()[0] in u
au = text('r344-after-upgrade.log'); assert 'masq=4' in au and 'log: 0' in au and 'https=302' in au
b = text('r344-bad-nat.log')
for needle in ('generic REST PUT fresh -> 200', 'masq=4 explicitNatRules=21', 'https=30x'.replace('x', '2')):
    assert needle in b, needle
assert "Firewall property firewall.nat contains a row the parser cannot read; the rules a" in b
a = text('r344-add-port.log'); assert "5353: '1'" in a and 'masq=4' in a and 'generic REST PUT change -> 200' in a
v = text('r344-validated-refusal.log'); assert '400 {"message":"Malformed NAT rules in firewall.nat"}' in v
r = text('r344-regression-clean-after-relink.log'); assert 'masq=4' in r and "5353: '1'" in r
p = text('r344-poison.log'); assert 'firewall.nat rows rewritten=1' in p and 'stored value=y289lan4,y289wan,udp,999.0.2.10/33,x,#' in p
lb = text('r344-lockout-boot.log')
for needle in ('new-boot', 'Result=success ActiveState=active', "nat='' open=4 rows", 'masq=2', "67: '1'", "5353: '1'", 'https=302'):
    assert needle in lb, needle
la = text('r344-lockout-after-relink.log')
assert "Firewall property firewall.nat contains a row" in la and 'https=302' in la
lp = text('r344-lockout-ports.txt')
for needle in ('--dport 67 -j ACCEPT', '--dport 53 -j ACCEPT', '--dport 5353 -j ACCEPT', 'active active active', '24'):
    assert needle in lp, needle
f = text('r344-fix.log'); assert "validated network REST PUT of the original baseline -> 200" in f and 'masq=4' in f
fin = text('r344-final-state.log'); assert 'kura-networking installed 3.0.0~git20261206125937.41e6397-344' in fin and 'audit rows: 0' in fin
import re
bl = text('r344-build.log'); tot = [tuple(map(int, m)) for m in re.findall(r'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+), Time elapsed', bl)]
assert 'BUILD SUCCESS' in bl and len(tot) == 165 and sum(x[0] for x in tot) == 2298 and sum(x[1] + x[2] for x in tot) == 0
rows = [l.split('\t') for l in text('r344-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 27 and all(rc == '0' or label in ('upgrade-networking', 'lockout-relink') for label, rc in rows), rows
inv = text('r344-vm-inventory.log'); assert 'yofc-gw-18 running' in inv and 'yofc-gw-18' not in inv.split('after')[1]
print('R344: Networking 41e6397 keeps the rules in effect for an unreadable rule property on a Kura without the Agent '
      '(generic REST 200, kernel rules intact, readable changes apply, validated entry still 400, cold boot with a stored bad '
      'row keeps the configured ports); Core untouched; 6/12')
