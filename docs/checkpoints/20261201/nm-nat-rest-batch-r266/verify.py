"""Cold-check the R266 refusal, no-write and admitted-batch records."""
import json
from pathlib import Path

evidence = Path(__file__).resolve().parent / 'evidence'
text = lambda name: (evidence / name).read_text()
exits = dict(line.split('\t') for line in text('r266-exit-codes.tsv').splitlines())

# The fix's own regression: three HTTP 200 misreports on the old code, 18/18 after the fix.
before = text('r266-rest-regression-before.log')
assert before.count('expected: <400> but was: <200>') == 6 and 'Tests run: 18, Failures: 3' in before
for name in ('rejectsTruncatedNatPolicyBeforeWritingEitherComponent(boolean)[1]',
            'rejectsTruncatedNatPolicyBeforeWritingEitherComponent(boolean)[2]',
            'rejectsInvalidMasqueradeWithoutNormalizingItToFalse'):
    assert f'.{name} -- Time elapsed' in before, name
after = text('r266-rest-regression-after.log')
assert 'Tests run: 18, Failures: 0, Errors: 0, Skipped: 0' in after and 'BUILD SUCCESS' in after
rows = [line.split('\t') for line in text('r266-formal-tests-summary.tsv').strip().splitlines()]
assert [row[0] for row in rows][-1] == 'TOTAL' and all(row[2:5] == ['0', '0', '0'] for row in rows)
assert rows[-1][1] == '2266' and sum(int(row[1]) for row in rows[:-1]) == 2266
lineage = text('r266-networking-lineage').split('\n')[0]
assert lineage.startswith('aaffc4bfa8d130e7eb69205d58d1e0d00cebc4fa Reject lossy NAT rules')
assert len(text('r266-deb-sha256s.txt').splitlines()) == 2
assert '-Dpackage.revision=266' in text('r266-build.command')

# Formal retained upgrade in the same Root, then the legal Main.
for step in ('staged-successor', 'stop-main', 'successor-unpack', 'unpacked-gate', 'successor-configure',
             'successor-site', 'actual-artifacts', 'successor-start', 'successor-policy',
             'successor-session-ready', 'successor-main', 'effective-provider'):
    assert exits[step] == '0', step
site = text('r266-successor-site.log')
assert site.count(': OK') >= 4 and 'MainPID=3330' in site and 'MainPID=2692' in site
main = text('r266-successor-main.log')
assert 'Uid:\t993\t993\t993\t993' in main and 'CapEff:\t0000000000000400' in main
assert 'NoNewPrivs:\t1' in main and 'Java Main 5674 lease /run/kura-key-service/writers/lease.lock' in main
assert 'Recovery HTTPS 200' in main
provider = text('r266-effective-provider.log')
assert '2dc02013e647a53e98908374f86e865a386129cb3d94653d9453c1ddc12f0be9' in provider
assert 'Bundle-Version: 3.0.0.20261203231233' in provider
assert 'org.eclipse.kura.net.firewall;version="[3.0,4.0)"' in provider
assert text('r266-build-qualifier').strip() == '20261203231233'

# The early GWT 404 is a probe race, recorded and explained.
assert exits['successor-session'] == exits['actual-http-readback'] == exits['actual-http-readback-settled'] == '1'
assert exits['rest-regression-before'] == '1'  # the reproduced defect on the old code
assert {k for k, v in exits.items() if v == '1'} == {
    'rest-regression-before', 'successor-session', 'actual-http-readback', 'actual-http-readback-settled'}
assert set(exits.values()) == {'0', '1'}
early = text('r266-successor-session.log')
assert early.rstrip().endswith('gwt\t404')
timing = text('r266-gwt-404-timing.log')
assert '2026-12-03 23:14:44.241706878 +0000 gwt-ready-early-404.html' in timing
assert 'Started oejs.ServerConnector@6c381ac6{SSL, (ssl, http/1.1)}{0.0.0.0:443}' in timing
rows = [line for line in timing.splitlines() if line.startswith('2026-12-03T23:14:4')]
connector = next(line for line in rows if '{0.0.0.0:443}' in line)
console = next(line for line in rows if 'o.e.k.w.Console - activate...' in line)
assert connector[:23] == '2026-12-03T23:14:42,934' and console[:23] == '2026-12-03T23:14:45,527'
body = (evidence / 'r266-gwt-ready-early-404.html').read_bytes()
assert len(body) == 154 and b'Error 404 Not Found' in body
assert 'gwt\t302' in text('r266-successor-session-ready.log')

# Both malformed batches: HTTP 400 with the exact message, nothing written at all.
for label, phase, prop in (('ipv4-malformed-rest', 'fresh', 'firewall.nat'),
                           ('ipv6-malformed-rest', 'reject', 'firewall.ipv6.nat')):
    assert exits[label] == '0'
    log = text(f'r266-{label}.log')
    assert f'put-{phase}\t400' in log and f'get-{phase}\t200' in log and 'gwt\t302' in log
    proof = next(json.loads(line) for line in text('r266-actual-http-readback.log').splitlines()
                 if line.startswith('{') and json.loads(line)['phase'] == phase)
    assert proof == {'errorStatus': 400, 'phase': phase, 'property': prop, 'providerValuesUnchanged': True}
captured = [text(f'r266-{name}.log') for name in
            ('before-rejection', 'after-ipv4-rejection', 'after-ipv6-rejection')]
# The refused bodies and the exact request forms.
assert json.loads((evidence / 'r266-write-fresh.json').read_bytes()) == {'message': 'Malformed NAT rules in firewall.nat'}
assert json.loads((evidence / 'r266-write-reject.json').read_bytes()) == {'message': 'Malformed NAT rules in firewall.ipv6.nat'}


def request(name):
    doc = json.loads((evidence / f'r266-request-{name}.json').read_bytes())
    assert doc['takeSnapshot'] is True
    props = {row['pid'].rsplit('.', 1)[-1]: row['properties'] for row in doc['configs']}
    value = lambda pid, key: props[pid][key]['value']
    return (value('NetworkConfigurationService', 'net.interface.y266lan.config.ip4.address'),
            value('FirewallConfigurationService', 'firewall.nat'),
            value('FirewallConfigurationServiceIPv6', 'firewall.ipv6.nat'))


address, v4, v6 = request('initial')
assert address == '192.0.2.1' and v4.count(',true,#') == 2 and v6.count(',true,#') == 2
address, v4, v6 = request('reject-v4')
p = 'y266lan,y266wan1,udp,192.0.2.10/32,203.0.113.77/32,true,#'
b = 'y266lan,y266wan2,udp,192.0.2.10/32,203.0.113.77/32,true,#'
assert address == '192.0.2.71' and v4 == f'{p};{p}{b}'
address, v4, v6 = request('reject-v6')
assert address == '192.0.2.72' and v6.count(',enabled,#') == 1 and v4.count(',true,#') == 2
address, v4, v6 = request('admitted')
assert address == '192.0.2.9' and v4.endswith(',false,#;') and v6.count(',true,#') == 2
assert captured[0] == captured[1] == captured[2]
for needle in ('-o y266wan1 -p udp -j MASQUERADE', '-o y266wan2 -p udp -j MASQUERADE',
               '192.0.2.1/24', 'snapshot_1796339599360.xml'):
    assert needle in captured[0], needle
assert exits['corrected-rest'] == exits['corrected-driver'] == exits['actual-http-readback-converged'] == '0'
assert 'put-after\t200' in text('r266-corrected-rest.log')
settled = next(json.loads(line) for line in text('r266-actual-http-readback-converged.log').splitlines()
               if line.startswith('{') and 'readbackAttempts' in line)
assert settled['readbackAttempts'] >= 1 and settled['kernelMatchesReadback'] and settled['ipv6PolicyUnchanged']
assert settled['v4Rule'].endswith('y266lan,y266wan2,udp,192.0.2.10/32,203.0.113.77/32,false,#')
final = text('r266-final-material.log')
assert '192.0.2.9/24' in final
ipv4_nat, ipv6_nat = final.split('-N postrouting-kura-ipf\n')[1:3]
assert '-o y266wan1 -p udp -j MASQUERADE' in ipv4_nat and '-o y266wan2 -p udp -j MASQUERADE' not in ipv4_nat
assert ipv6_nat.count('-j MASQUERADE') == 2
snapshots = lambda t: {line for line in t.splitlines() if line.startswith('SHA ') and '/user/snapshots/' in line}
assert snapshots(captured[0]) < snapshots(final) and len(snapshots(final)) == 4
assert any('snapshot_1796389651461.xml' in line for line in snapshots(final))

# Normal shutdown, cold read of every attested file, protected scenes unchanged.
assert exits['park'] == exits['cold-material'] == exits['protected-after'] == '0'
cold = text('r266-cold-material.log').splitlines()
assert cold[0].endswith(' exited 0 false []') and len(cold) == 53
attested = {parts[2].strip(): parts[1] for parts in (line.split(' ', 2) for line in final.splitlines() if line.startswith('SHA '))}
cold_files = {line.split(' ', 1)[1].strip(): line.split(' ', 1)[0] for line in cold[1:]}
assert cold_files == attested and len(cold_files) == 52
assert text('r266-protected-before.log') == text('r266-protected-after.log')
other = text('r266-other-protected-state').splitlines()
assert other[0].startswith('b0328fa53af63ed6796d92662c499142033afc74d8637a3b6b822b08d59b85b0 exited 0 ')
assert other[1].startswith('5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27 running 665273 ')
assert text('r266-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
assert 'removed 13 target dirs' in text('r266-cleanup.tsv')
print('R266: 3 reproduced HTTP 200 misreports fixed (18/18, 2266/2266); 2 malformed batches refused with 400 '
      'and zero writes; admitted batch applied; 52 cold-verified files; R190/R21/R208/R229 unchanged')
