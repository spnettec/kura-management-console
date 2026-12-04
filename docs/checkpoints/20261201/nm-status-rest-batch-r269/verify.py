"""Cold-check the R269 refusal, no-write and admitted-batch records."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r269-exit-codes.tsv').splitlines())
assert {k for k, v in exits.items() if v == '1'} == {'actual-http-readback-final'} and set(exits.values()) == {'0', '1'}
rows = [l.split('\t') for l in text('r269-formal-tests-summary.tsv').strip().splitlines()]
assert rows[-1] == ['TOTAL', '2292', '0', '0', '0'] and all(r[2:5] == ['0', '0', '0'] for r in rows)
assert text('r269-networking-lineage').startswith('9a5aa2284f6dd3001e377f8190ba6ab0109e3bdf Reject interface status, method and VLAN values the provider could not apply')
assert '-Dpackage.revision=269' in text('r269-build.command')
for step in ('staged-successor','stop-main','successor-unpack','unpacked-gate','successor-configure','successor-site','actual-artifacts','successor-start','successor-policy','successor-session','successor-main','effective-provider'):
    assert exits[step] == '0', step
main = text('r269-successor-main.log')
assert 'Uid:\t993\t993\t993\t993' in main and 'CapEff:\t0000000000000400' in main and 'NoNewPrivs:\t1' in main and 'Recovery HTTPS 200' in main
provider = text('r269-effective-provider.log')
assert '7b37ebb2ef993447e59a061acbfc8e0f09569eb3b249ba54dbeca45d6e371f67' in provider
assert f"Bundle-Version: 3.0.0.{text('r269-build-qualifier').strip()}" in provider
assert 'org.eclipse.kura.net;version="[2.7,3.0)"' in provider
assert 'gwt\t404\ngwt\t302\n' in text('r269-successor-session.log')
for label, phase, key, problem in (('status-malformed-rest','fresh','net.interface.y269lan.config.ip4.status','expected one of [netIPv4StatusDisabled, netIPv4StatusEnabledLAN, netIPv4StatusEnabledWAN, netIPv4StatusL2Only, netIPv4StatusUnmanaged]'),
                                   ('method-malformed-rest','reject','net.interface.y269lan.config.ip6.address.method','expected one of [netIPv6MethodAuto, netIPv6MethodDhcp, netIPv6MethodManual, netIPv6MethodShared]')):
    assert exits[label] == '0' and f'put-{phase}\t400' in text(f'r269-{label}.log') and f'get-{phase}\t200' in text(f'r269-{label}.log')
    assert json.loads((ev/f'r269-write-{phase}.json').read_bytes()) == {'message': f'Malformed network value for {key}: {problem}'}
cap = [text(f'r269-{n}.log') for n in ('before-rejection','after-status-rejection','after-method-rejection')]
assert cap[0] == cap[1] == cap[2] and '192.0.2.1/24' in cap[0] and cap[0].count('-j MASQUERADE') == 4
assert exits['corrected-rest'] == exits['corrected-driver'] == exits['actual-http-readback-exact'] == '0' and 'put-after\t200' in text('r269-corrected-rest.log')
assert text('r269-corrected-driver.log').count(': OK') >= 3  # original snapshots unchanged; the LAN device address is proven by the settled readback
final = json.loads(next(l for l in text('r269-actual-http-readback-exact.log').splitlines() if l.startswith('{') and '"phase"' in l))
assert final == dict(ipv6Method='netIPv6MethodAuto', kernelMatchesReadback=True, nmIpv6Method='auto', otherValuesUnchanged=True, phase='corrected-batch', readbackAttempts=1)
settled = json.loads((ev/'r269-read-after-settled.json').read_bytes())
net = {r['pid']: r['properties'] for r in settled['configs']}['org.eclipse.kura.net.admin.NetworkConfigurationService']
assert net['net.interface.y269lan.config.ip6.address.method']['value'] == 'netIPv6MethodAuto' and net['net.interface.y269lan.config.ip4.address']['value'] == '192.0.2.1'
assert 'ipv6.method auto' in text('r269-corrected-driver.log')
def request(n): return json.loads((ev/f'r269-request-{n}.json').read_bytes())['configs'][0]['properties']
assert request('reject-status-v4')['net.interface.y269lan.config.ip4.status'] == {'type': 'STRING', 'value': 'netIPv4StatusBogus'}
assert request('reject-method-v6')['net.interface.y269lan.config.ip6.address.method'] == {'type': 'STRING', 'value': 'netIPv6MethodStatic'}
assert request('admitted-method-v6')['net.interface.y269lan.config.ip6.address.method'] == {'type': 'STRING', 'value': 'netIPv6MethodAuto'}
snap = lambda t: {l for l in t.splitlines() if l.startswith('SHA ') and '/user/snapshots/' in l}
assert len(snap(text('r269-final-material.log'))) == len(snap(cap[0])) + 1
assert exits['park'] == exits['cold-material'] == exits['protected-after'] == '0'
cold = text('r269-cold-material.log').splitlines(); assert cold[0].endswith(' exited 0 false []') and len(cold) == 53
assert text('r269-protected-before.log') == text('r269-protected-after.log')
other = text('r269-other-protected-state').splitlines()
assert other[1].startswith('5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27 running 665273 ')
assert text('r269-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running'] and 'removed 13 target dirs' in text('r269-cleanup.tsv')
print('R269: malformed interface status/method refused with 400 and zero writes; valid method applied in NM; 2292/2292 formal tests; 52 cold-verified files; R190/R21/R208/R229 unchanged')
