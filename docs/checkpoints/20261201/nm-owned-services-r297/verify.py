"""Cold-check R297: option A — the owned gateway restores its Core-owned DHCP/DNS services about 10 s after a real boot (Networking 729c661)."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('build/lineage').strip().startswith('networking') and '729c661' in text('build/lineage')
assert text('build/deb-sha256s.txt').split()[0] == 'ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3'
assert text('build/formal-tests-summary.tsv').strip().splitlines()[-1] == 'TOTAL\t2293\t0\t0\t0'
exits = dict(l.split('\t') for l in text('vm/exit-codes.tsv').splitlines() if '\t' in l)
for name in ('companion-install', 'lan-fixture', 'configure-lan', 'baseline-active', 'baseline-history', 'commission', 'handover', 'approved-owner', 'unprepared-boot',
             'boot-id', 'relink', 'cold-observe', 'resolver-fixture', 'owned-services-state', 'service-packets', 'final-state', 'park'):
    assert exits[name] == '0', name
assert exits['install'] == '1' and exits['prepare-cold'] == '1'  # documented script tails; the product steps succeeded
assert '== install done ==' in text('vm/install.log') and 'enabled enabled enabled enabled' in text('vm/prepare-cold.log')
handover = text('vm/handover.log')
assert "'state': 'COMMITTED', 'operationId': 'd5499e1f-c370-4e10-8ad1-d77a02ea9b9b'" in handover
assert "Original listener PIDs while Core Main is stopped {'kura-dhcp.service': '17208', 'named.service': '16677', 'NetworkManager.service': '14873'}" in handover
observe = text('vm/cold-observe.log'); assert '"state":"REBOUND"' in observe and 'refused=0 handover-refused=0' in observe
latency = text('vm/boot2-restore-latency.log')
assert 'Dec 05 18:29:49.824913' in latency and 'Dec 05 18:30:00' in latency and 'ActiveState=active ActiveEnterTimestamp=Sat 2026-12-05 18:30:00 CST' in latency
assert 'DHCP configuration refused' not in latency
state = text('vm/owned-services-state.log')
for needle in ('Id=named.service ActiveState=active', 'Id=kura.service ActiveState=active', '192.0.2.1:53 [2001:db8:235::1]:53',
               'dhcp-range=tag:y289lan4,set:y289lan4,192.0.2.110,192.0.2.115,255.255.255.0,3600s', 'dhcp-option=tag:y289lan4,6,192.0.2.1', 'services only)... Done.'):
    assert needle in state, needle
packets = text('vm/service-packets.log')
for needle in ('DHCPACK IP=192.0.2.115 DNS=192.0.2.1 Router=192.0.2.1 NetworkMask=255.255.255.0 Lease=3600 Server=192.0.2.1',
               'DNS UDP server=192.0.2.1 label=owned-v4-udp.r297.test family=IPv4 value=203.0.113.235',
               'DNS UDP server=2001:db8:235::1 label=owned-v6-udp.r297.test family=IPv6 value=2001:db8:ffff::235',
               'DNS TCP server=192.0.2.1 label=owned-v4-tcp.r297.test family=IPv4 value=203.0.113.235',
               'DNS TCP server=2001:db8:235::1 label=owned-v6-tcp.r297.test family=IPv6 value=2001:db8:ffff::235', 'nameserver 198.51.100.2'):
    assert needle in packets, needle
queries = [l for l in packets.splitlines() if 'query[' in l and 'owned-' in l]
assert len(queries) == 4 and all('from 198.51.100.1' in l for l in queries)
final = text('vm/final-state.log')
for needle in ('802bccc2-04d8-4d4f-be23-408bd4ada568', 'Main 1080 uid 999 nnp 1 lease /run/kura-key-service/writers/lease.lock', 'refused=0 handover-refused=0 dhcp-refused=0', 'https=302'):
    assert needle in final, needle
first = text('attempt-1-empty-mirror/handover.log'); assert "Startup activate {'state': 'COMMITTED'" in first and 'AssertionError' in first
assert 'Id=kura-dhcp.service ActiveState=inactive' in text('attempt-2-no-retry/owned-services-state.log')
third = text('attempt-3-60s-latency/restore-latency-detail.log'); assert '18:08:02.929184' in third  # DHCP actor only started 60 s after the owned update began
assert 'nameserver 198.51.100.2' in text('vm/resolver-fixture.log')  # pinned (the symlink form is evidenced in attempt 3)
print('R297: Networking 729c661 — the owned OrbStack gateway restored kura-dhcp about 10 s after the owned Main started, served a DHCP lease and '
      'forwarded dual-stack UDP/TCP DNS; the three earlier attempts (mirror read, no retry, 60 s await) are kept as evidence')
