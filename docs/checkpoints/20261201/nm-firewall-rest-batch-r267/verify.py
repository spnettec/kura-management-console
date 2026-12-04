"""Cold-check the R267 refusal, no-write and admitted-batch records."""
import json
from pathlib import Path

evidence = Path(__file__).resolve().parent / 'evidence'
text = lambda name: (evidence / name).read_text()
exits = dict(line.split('\t') for line in text('r267-exit-codes.tsv').splitlines())
assert {k for k, v in exits.items() if v == '1'} == {'actual-http-readback-converged', 'actual-http-readback-settled'}
assert set(exits.values()) == {'0', '1'}

rows = [line.split('\t') for line in text('r267-formal-tests-summary.tsv').strip().splitlines()]
assert rows[-1][0] == 'TOTAL' and rows[-1][1] == '2270' and all(row[2:5] == ['0', '0', '0'] for row in rows)
assert sum(int(row[1]) for row in rows[:-1]) == 2270
assert text('r267-networking-lineage').startswith(
    '9aea735b554210158f5f122d3deb50af14868fa9 Reject firewall rule rows the legacy parsers would drop')
assert '-Dpackage.revision=267' in text('r267-build.command')
assert len(text('r267-deb-sha256s.txt').splitlines()) == 2

for step in ('staged-successor', 'stop-main', 'successor-unpack', 'unpacked-gate', 'successor-configure',
             'successor-site', 'actual-artifacts', 'successor-start', 'successor-policy', 'successor-session',
             'successor-main', 'effective-provider'):
    assert exits[step] == '0', step
site = text('r267-successor-site.log')
assert site.count(': OK') >= 4 and 'MainPID=' in site
main = text('r267-successor-main.log')
assert 'Uid:\t993\t993\t993\t993' in main and 'CapEff:\t0000000000000400' in main and 'NoNewPrivs:\t1' in main
assert 'Java Main' in main and 'lease /run/kura-key-service/writers/lease.lock' in main and 'Recovery HTTPS 200' in main
provider = text('r267-effective-provider.log')
assert '87414979006f6c4ad244b121ed8957f45f5f4e5af4a3ec3f53ddb700f964a018' in provider
qualifier = text('r267-build-qualifier').strip()
assert f'Bundle-Version: 3.0.0.{qualifier}' in provider
assert 'org.eclipse.kura.core.net;version="[1.2,2.0)"' in provider and 'org.eclipse.kura.net.firewall;version="[3.0,4.0)"' in provider
session = text('r267-successor-session.log')
assert 'gwt\t404\ngwt\t302\n' in session and 'get-ready\t200' in session

for label, phase, prop in (('open-ports-malformed-rest', 'fresh', 'firewall.open.ports'),
                           ('port-forwarding-malformed-rest', 'reject', 'firewall.ipv6.port.forwarding')):
    assert exits[label] == '0'
    log = text(f'r267-{label}.log')
    assert f'put-{phase}\t400' in log and f'get-{phase}\t200' in log
    assert json.loads((evidence / f'r267-write-{phase}.json').read_bytes()) == {'message': f'Malformed firewall rules in {prop}'}
captured = [text(f'r267-{n}.log') for n in ('before-rejection', 'after-open-ports-rejection', 'after-port-forwarding-rejection')]
assert captured[0] == captured[1] == captured[2]
for needle in ('-p tcp -m tcp --dport 22 -j ACCEPT', '-p tcp -m tcp --dport 443 -j ACCEPT', '192.0.2.1/24', '-j MASQUERADE'):
    assert needle in captured[0], needle
assert '-A forward-kura-pf -j RETURN' in captured[0] and captured[0].count('-A forward-kura-pf') == 2

assert exits['corrected-rest'] == exits['corrected-driver'] == exits['actual-http-readback-normalized'] == '0'
assert 'put-after\t200' in text('r267-corrected-rest.log')
driver = text('r267-corrected-driver.log')
assert driver.count('-p tcp -m tcp --dport') == 3 and '--dport 8080 -j ACCEPT' in driver
normalized = next(json.loads(line) for line in text('r267-actual-http-readback-normalized.log').splitlines()
                  if line.startswith('{') and '"phase"' in line)
assert normalized['kernelMatchesReadback'] and normalized['natUnchanged'] and normalized['address'] == '192.0.2.9'
assert normalized['openPorts'] == '22,tcp,0.0.0.0/0,,,,,#;443,tcp,0.0.0.0/0,,,,,#;8080,tcp,0.0.0.0/0,,,,,#'
assert normalized['ipv6PortForwarding'] == 'y267lan,y267wan1,2001:db8:267:1:0:0:0:10,tcp,8443,80,true,0:0:0:0:0:0:0:0/0,,,#'
settled = json.loads((evidence / 'r267-read-after-settled.json').read_bytes())
values = {row['pid']: row['properties'] for row in settled['configs']}
lan = values['org.eclipse.kura.net.admin.NetworkConfigurationService']['net.interface.y267lan.config.ip4.address']
assert lan['value'] == '192.0.2.9'
final = text('r267-final-material.log')
input4, rest = final.split('-N input-kura\n', 1)[0], final
for port in (22, 443, 8080):
    assert f'-A input-kura -p tcp -m tcp --dport {port} -j ACCEPT' in final, port
assert '-A forward-kura-pf -d 2001:db8:267:1::10/128 -i y267lan -o y267wan1 -p tcp -m tcp -j ACCEPT' in final
assert final.count('-j MASQUERADE') == 4
snapshots = lambda t: {line for line in t.splitlines() if line.startswith('SHA ') and '/user/snapshots/' in line}
assert len(snapshots(final)) == len(snapshots(captured[0])) + 1 and snapshots(captured[0]) < snapshots(final)
assert any('snapshot_1796391075928.xml' in line for line in snapshots(final))

assert exits['park'] == exits['cold-material'] == exits['protected-after'] == '0'
cold = text('r267-cold-material.log').splitlines()
assert cold[0].endswith(' exited 0 false []') and len(cold) == 53
attested = {p[2].strip(): p[1] for p in (l.split(' ', 2) for l in final.splitlines() if l.startswith('SHA '))}
cold_files = {l.split(' ', 1)[1].strip(): l.split(' ', 1)[0] for l in cold[1:]}
assert cold_files == attested and len(cold_files) == 52
assert text('r267-protected-before.log') == text('r267-protected-after.log')
other = text('r267-other-protected-state').splitlines()
assert other[0].startswith('b0328fa53af63ed6796d92662c499142033afc74d8637a3b6b822b08d59b85b0 exited 0 ')
assert other[1].startswith('5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27 running 665273 ')
assert text('r267-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
assert 'removed 13 target dirs' in text('r267-cleanup.tsv')
print('R267: firewall open-port and port-forwarding rows the legacy parsers drop are refused with 400 and zero '
      'writes (2270/2270 formal tests); admitted batch applied in kernel and normalized readback; 52 cold-verified '
      'files; R190/R21/R208/R229 unchanged')
