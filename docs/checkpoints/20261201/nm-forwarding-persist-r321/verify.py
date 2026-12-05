#!/usr/bin/env python3
"""R321: the Agent persists the forwarding families an imported policy needs (root action), enabling the owned
companion units; a fresh gateway with IPv6 NAT then recovers by itself from its owned cold boot (REBOUND, refused 0)."""
import hashlib, json, os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
pins = {row.split('\t')[0]: row.split('\t') for row in text('build/input-pins.tsv').splitlines()}
assert pins['agent'][2] == pins['observer'][2] == '3e34e7a' and 'r321.3e34e7a-1' in pins['agent'][3]
assert text('build/agent-revision').strip() == '3e34e7ab49ffe6eaa0b6b128e9a64356f5c143c1'
build = text('build/arm64-build.log')
for needle in ('persist_applies_the_file_idempotently_and_enables_the_companion_units ... ok', 'test result: ok. 8 passed; 0 failed',
               '05d6e1995c0e7a5a81451177a2a632a53cc7e6b19b0d7ef8be46e756b6ab7099', 'ed97ed32ce8ff3c23d5705e91a03b86f91c62886a1b1806260cb239a7bffb3f3'):
    assert needle in build, needle
i = text('install.log'); assert '== install done ==' in i and f"PACKAGE-PAIR core={pins['core'][1]} agent={pins['agent'][1]}" in i
c = text('commission.log')
for needle in ('Operation 4db618eb-1ab6-4602-8bcd-7671ae40101d', '(175, 0) (175, 132)', "'state': 'FENCED'", 'Confirmed policy, inode, SHA'):
    assert needle in c, needle
h = text('handover.log'); assert "'STARTUP_VERIFIED'" in h and "'state': 'COMMITTED', 'operationId': '4db618eb-1ab6-4602-8bcd-7671ae40101d'" in h
u = text('unprepared-observe.log'); assert 'refused=1' in u and 'REBOUND' not in u and 'Core cold boot requires original firewall restore and rebind' in u
assert '90-yofc-nm-owned-forwarding.conf' in u  # named by the observation only; stat reports it absent
assert 'No such file' in u
p = text('prepare-cold.log')
review = json.loads(p[p.index('{"bootPrerequisites"'):p.index('\n', p.index('{"bootPrerequisites"'))])['bootPrerequisites']
assert review['requiredFamilies'] == {'ipv4': True, 'ipv6': True} and review['sysctlFilePresent'] is False and review['sysctlFileCoversRequiredFamilies'] is False
assert review['forwardingNow'] == {'ipv4': True, 'ipv6': False} and review['forwardingReadyNow'] is False
assert review['unitsEnabled'] == {'kura-management-agent-v2.service': True, 'kura-management-nm-firewall-boot.service': False,
                                  'kura-management-nm-writer.socket': False, 'kura-management-nm-observer.socket': False}
applied = p[p.index('{"applied"'):p.index('\n', p.index('{"applied"'))]
applied = json.loads(applied)
assert applied['sysctlFileRewritten'] is True and applied['sysctlFileSha256'] == '6fcb7d848de15d8142bcef158c0ecf0bc5f3110fc81edf3a06ca61054c5e8813'
assert applied['unitsAllEnabledNow'] is True and len(applied['unitsEnabledNow']) == 3
for needle in ('idempotent 6fcb7d848de15d81', '644 root:root /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf',
               'net.ipv4.ip_forward = 1', 'net.ipv6.conf.all.forwarding = 1', 'enabled enabled enabled enabled',
               'Staged next boot with committed operation 4db618eb-1ab6-4602-8bcd-7671ae40101d'):
    assert needle in p, needle
assert hashlib.sha256(open(os.path.join(here, 'evidence/control/prepare-cold.sh'), 'rb').read()).hexdigest()  # control copy present
o = text('cold-observe.log')
for needle in ('new-boot', 'same-root', '"bootId":"b696a3ff-b322-43e9-8f58-7179bdf715cb","state":"REBOUND"', 'refused=0 handover-refused=0',
               'kura-management-nm-firewall-boot.service ActiveState=active SubState=exited  Result=success', 'kura.service ActiveState=active SubState=running',
               '644 root:root /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf'):
    assert needle in o, needle
assert 'FORBIDDEN' not in o and 'ActiveState=failed' not in o
s = text('service-packets.log'); assert "AssertionError: ('0x8182', 1, 0)" in s  # first forwarded query ~40 s after relink: SERVFAIL
s = text('service-packets-retry2.log')
for needle in ('DNS UDP server=192.0.2.1', 'DNS UDP server=2001:db8:235::1', 'DNS TCP server=192.0.2.1', 'DNS TCP server=2001:db8:235::1', 'nameserver 198.51.100.2'):
    assert needle in s, needle
assert s.count('from 198.51.100.1') == 4
v = text('v6frag-owned.log')
for needle in ('forwarding v4/v6: 1 1', 'client return size=96', 'client return size=2440', 'server received size=2440 from 2001:db8:235:237::1',
               'wan fragment src=2001:db8:235:237::1 dst=2001:db8:235:237::77', 'offset=1448 more=0 length=1000', 'outbound fragmented datagrams with translated source: 1'):
    assert needle in v, needle
t = text('third-cold-observe.log'); assert '"bootId":"3c3f168b-1fbc-4de7-a5c3-3c91b4536258","state":"REBOUND"' in t and 'refused=0' in t
d = text('dualwan-regression.log')
for needle in ('{"label": "primary-1", "via": "wan1", "echoVerified": true}', '{"label": "backup-1", "via": "wan2", "echoVerified": true}',
               '{"label": "primary-2", "via": "wan1", "echoVerified": true}', 'rollbacks/rejects: 0', 'nft masq v4: 4 v6: 1', 'refused=0'):
    assert needle in d, needle
f = text('final-state-third.log'); assert 'kura-management-agent installed 0.1.0~r321.3e34e7a-1' in f and 'audit-clean' in f and 'refused=0 handover-refused=0 dhcp-refused=0' in f
a = text('first-pass/prepare-cold.log'); assert '644 root:kura-management /etc/sysctl.d/90-yofc-nm-owned-forwarding.conf' in a  # first build 13b2529, corrected by 3e34e7a
a = text('first-pass/cold-observe.log'); assert '"state":"REBOUND"' in a and 'refused=0' in a
print('R321: Agent 3e34e7a persists the imported policy\'s forwarding families (sysctl.d root:root 0644, idempotent) and enables the owned '
      'companion units; a fresh IPv6-NAT gateway recovers from its owned cold boots by itself (REBOUND x2, refused 0), DHCP/DNS, fragmented '
      'IPv6 through the owned NAT and dual-WAN failover pass; the R318 defect is fixed on the branch (not in v2026.12.0-yofc); 5/12 pending #6 sign-off')
