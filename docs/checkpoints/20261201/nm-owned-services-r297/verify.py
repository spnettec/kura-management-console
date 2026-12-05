"""Cold-check R297: under option A the owned gateway restores its Core-owned DHCP/DNS services after a real boot (Networking 39c4b0c)."""
from pathlib import Path
import json
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('build/lineage').strip().startswith('networking') and '39c4b0c' in text('build/lineage')
assert text('build/deb-sha256s.txt').split()[0] == 'dcfd6a22dfd1e1902eb351dee77ae28602a511a314510c2638c8275c0082ed4e'
assert text('build/formal-tests-summary.tsv').strip().splitlines()[-1] == 'TOTAL\t2293\t0\t0\t0'
exits = dict(l.split('\t') for l in text('vm/exit-codes.tsv').splitlines() if '\t' in l)
for name in ('companion-install', 'lan-fixture', 'configure-lan', 'baseline-active', 'baseline-history', 'commission', 'handover', 'approved-owner', 'unprepared-boot',
             'boot-id', 'relink', 'cold-observe', 'resolver-fixture', 'owned-services-state', 'service-packets', 'final-state', 'park'):
    assert exits[name] == '0', name
assert exits['install'] == '1' and exits['prepare-cold'] == '1'  # documented script tails (observer version print; no NM history yet); the product steps succeeded
assert '== install done ==' in text('vm/install.log') and 'enabled enabled enabled enabled' in text('vm/prepare-cold.log')
handover = text('vm/handover.log'); assert "'state': 'COMMITTED', 'operationId': '7f92aac6-7eb7-4a56-b6d4-3bcda81314db'" in handover
assert "Original listener PIDs while Core Main is stopped {'kura-dhcp.service': '17195', 'named.service': '16662', 'NetworkManager.service': '14861'}" in handover
observe = text('vm/cold-observe.log'); assert '"state":"REBOUND"' in observe and 'refused=0 handover-refused=0' in observe
timeline = text('vm/owned-services-timeline.log')
for needle in ('wait for the confirmed network configuration', 'Update NetworkConfigurationService (network owned by the Agent; DHCP/DNS services only)...', 'Update NetworkConfigurationService (services only)... Done.'):
    assert needle in timeline, needle
assert timeline.index('wait for the confirmed') < timeline.index('DHCP/DNS services only)...')
state = text('vm/owned-services-state.log')
for needle in ('Id=kura-dhcp.service ActiveState=active', 'Id=named.service ActiveState=active', 'Id=kura.service ActiveState=active', '192.0.2.1:53 [2001:db8:235::1]:53',
               'dhcp-range=tag:y289lan4,set:y289lan4,192.0.2.110,192.0.2.115,255.255.255.0,3600s', 'dhcp-option=tag:y289lan4,6,192.0.2.1'):
    assert needle in state, needle
packets = text('vm/service-packets.log')
for needle in ('DHCPACK IP=192.0.2.114 DNS=192.0.2.1 Router=192.0.2.1', 'DNS UDP server=192.0.2.1 label=owned-v4-udp.r297.test family=IPv4 value=203.0.113.235',
               'DNS UDP server=2001:db8:235::1 label=owned-v6-udp.r297.test family=IPv6 value=2001:db8:ffff::235',
               'DNS TCP server=192.0.2.1 label=owned-v4-tcp.r297.test family=IPv4 value=203.0.113.235',
               'DNS TCP server=2001:db8:235::1 label=owned-v6-tcp.r297.test family=IPv6 value=2001:db8:ffff::235',
               'nameserver 198.51.100.2'):
    assert needle in packets, needle
assert sum(1 for l in packets.splitlines() if 'query[' in l and 'owned-' in l) == 4 and all('from 198.51.100.1' in l for l in packets.splitlines() if 'query[' in l)
final = text('vm/final-state.log')
for needle in ('a9dd4a53-e07e-4bde-a2ec-700a96dc5c9e', 'Main 1098 uid 999 nnp 1 lease /run/kura-key-service/writers/lease.lock', 'refused=0 handover-refused=0 dhcp-refused=0', 'https=302'):
    assert needle in final, needle
first = text('attempt-1-empty-mirror/handover.log'); assert "Startup activate {'state': 'COMMITTED'" in first and 'AssertionError' in first
second = text('attempt-2-no-retry/owned-services-state.log'); assert 'Id=kura-dhcp.service ActiveState=inactive' in second
assert '/opt/orbstack-guest/etc/resolv.conf' in text('vm/resolver-fixture.log')
print('R297: with Networking 39c4b0c the owned OrbStack gateway restored kura-dhcp (full model) and the Kura-configured named after a real boot, '
      'served a DHCP lease and forwarded dual-stack UDP/TCP DNS; the first two attempts (mirror read, no retry) are kept as evidence')
