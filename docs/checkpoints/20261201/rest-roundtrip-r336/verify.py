#!/usr/bin/env python3
"""R336: the network configuration GET body (materialised defaults with prefix -1) is refused by the release Networking
and accepted after the in-place upgrade to the build that lets an address family without an address keep prefix -1;
a static-address family with prefix -1 is still refused with zero writes."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
patch = text('r336-networking-commit-3b05b49.patch')
for needle in ('private static boolean familyHasNoAddress', 'minusOneIsUnset && number == -1',
               'void writesBackTheUnsetPrefixOfAFamilyWithoutAnAddress', 'void stillRefusesAnUnsetPrefixNextToAStaticAddress'):
    assert needle in patch, needle
without = text('r336-bundle-tests-without-fix.log')
assert 'writesBackTheUnsetPrefixOfAFamilyWithoutAnAddress' in without and 'expected: <200> but was: <400>' in without and 'BUILD FAILURE' in without
assert 'Tests run: 48, Failures: 0, Errors: 0, Skipped: 0' in text('r336-bundle-tests.log')
b = text('r336-build.log')
assert 'BUILD SUCCESS' in b and 'BUILD FAILURE' not in b and '[ERROR]' not in b
import re
tot = [tuple(map(int, m)) for m in re.findall(r'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+), Time elapsed', b)]
assert len(tot) == 165 and sum(t[0] for t in tot) == 2297 and sum(t[1] + t[2] for t in tot) == 0, (len(tot), sum(t[0] for t in tot))
assert 'git20261206083847.3b05b49-336' in b and 'd01c776c4d38ad30101076d64093b461bc04ec51dce3c28e56944f42819096c6' in text('r336-deb-sha256.txt')
# release Networking: the materialised read-back is refused
for n in ('r336-roundtrip-before.log', 'r336-roundtrip-before-retry.log'):
    r = text(n)
    assert 'body carries 8 unset (-1) prefixes; put -> put-' in r and '\t400' in r and r.count('Malformed network value for net.interface.y289wan2.config.ip6.prefix: expected an IPv6 prefix between 0 and 128') == 1, n
s = text('r336-roundtrip-before-submitted.log')
assert 'body carries 0 unset (-1) prefixes; put -> put-fresh\t200' in s
u = text('r336-upgrade-networking.log')
for needle in ('before: 3.0.0~git20261205102111.729c661-297', 'networking upgrade rc=0', 'after: 3.0.0~git20261206083847.3b05b49-336', 'gwt https 302', ': OK'):
    assert needle in u, needle
assert u.count(': OK') == 5
jar = text('r336-built-jar-sha256.txt').split()[0]
assert jar in u
a = text('r336-roundtrip-after.log')
assert 'body carries 8 unset (-1) prefixes; put -> put-after\t200' in a and 'network diff after the PUT:\nsnapshot files: 1' in a
i = text('r336-roundtrip-invalid.log')
assert 'put-reject\t400 {"message":"Malformed network value for net.interface.y289wan.config.ip6.prefix' in i
assert "net.interface.y289wan.config.ip6.prefix {'value': -1, 'type': 'SHORT'} -> {'value': 64, 'type': 'SHORT'}" in i
assert "net.interface.y289edit.config.ip4.address {'value': '203.0.113.9', 'type': 'STRING'} -> {'value': '203.0.113.1', 'type': 'STRING'}" in i
c = text('r336-cold-restart.log')
assert 'gwt https 302' in c and c.count(':activated') == 4 and '203.0.113.1/24' in c and 'audit-clean' in c
f = text('r336-final-state.log')
assert 'kura-networking installed 3.0.0~git20261206083847.3b05b49-336' in f and 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1' in f
rows = [l.split('\t') for l in text('r336-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 17 and all(rc == '0' or label == 'install' for label, rc in rows), rows
v = text('r336-vm-inventory.log')
assert 'yofc-gw-11 running' in v and v.split('after')[1].count('yofc-') == 1
print('R336: release Networking refuses the materialised GET body (400 x2); kura-networking 3b05b49 (2297/0) accepts it after an '
      'in-place upgrade (200, no diff), still refuses prefix -1 next to a static address with zero writes; 5/12')
