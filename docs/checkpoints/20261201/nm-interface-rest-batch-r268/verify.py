"""Cold-check the R268 refusal, no-write and admitted-batch records."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r268-exit-codes.tsv').splitlines())
assert {k for k, v in exits.items() if v == '1'} == {'actual-http-readback-converged'} and set(exits.values()) == {'0', '1'}
rows = [l.split('\t') for l in text('r268-formal-tests-summary.tsv').strip().splitlines()]
assert rows[-1] == ['TOTAL', '2284', '0', '0', '0'] and all(r[2:5] == ['0', '0', '0'] for r in rows)
assert text('r268-networking-lineage').startswith('52e164b0b203cbdc0d0f0064fa30c8d9017e0c90 Reject interface values the NetworkManager provider could not apply')
assert '-Dpackage.revision=268' in text('r268-build.command')
for step in ('staged-successor','stop-main','successor-unpack','unpacked-gate','successor-configure','successor-site','actual-artifacts','successor-start','successor-policy','successor-session','successor-main','effective-provider'):
    assert exits[step] == '0', step
main = text('r268-successor-main.log')
assert 'Uid:\t993\t993\t993\t993' in main and 'CapEff:\t0000000000000400' in main and 'NoNewPrivs:\t1' in main and 'Recovery HTTPS 200' in main
provider = text('r268-effective-provider.log')
assert '86594f4f363d0eee5f3858127ae4a55d83bf7d35f3f97d7dc641b9aa05c0958a' in provider
assert f"Bundle-Version: 3.0.0.{text('r268-build-qualifier').strip()}" in provider
assert 'org.eclipse.kura.net;version="[2.7,3.0)"' in provider
assert 'gwt\t404\ngwt\t302\n' in text('r268-successor-session.log')
for label, phase, key, problem in (('address-malformed-rest','fresh','net.interface.y268lan.config.ip4.address','expected an IPv4 address'),
                                   ('prefix-malformed-rest','reject','net.interface.y268lan.config.ip6.prefix','expected an IPv6 prefix between 0 and 128')):
    assert exits[label] == '0' and f'put-{phase}\t400' in text(f'r268-{label}.log') and f'get-{phase}\t200' in text(f'r268-{label}.log')
    assert json.loads((ev/f'r268-write-{phase}.json').read_bytes()) == {'message': f'Malformed network value for {key}: {problem}'}
cap = [text(f'r268-{n}.log') for n in ('before-rejection','after-address-rejection','after-prefix-rejection')]
assert cap[0] == cap[1] == cap[2] and '192.0.2.1/24' in cap[0] and cap[0].count('-j MASQUERADE') == 4
assert exits['corrected-rest'] == exits['corrected-driver'] == exits['actual-http-readback-final'] == '0' and 'put-after\t200' in text('r268-corrected-rest.log')
assert text('r268-corrected-driver.log').count(': OK') >= 3  # original snapshots unchanged; the LAN device address is proven by the settled readback
final = json.loads(next(l for l in text('r268-actual-http-readback-final.log').splitlines() if l.startswith('{') and '"phase"' in l))
assert final == dict(kernelMatchesReadback=True, lanAddress='192.0.2.9', lanDevice='192.0.2.9/24', otherValuesUnchanged=True, phase='corrected-batch', readbackAttempts=1)
settled = json.loads((ev/'r268-read-after-settled.json').read_bytes())
net = {r['pid']: r['properties'] for r in settled['configs']}['org.eclipse.kura.net.admin.NetworkConfigurationService']
assert net['net.interface.y268lan.config.ip4.address']['value'] == '192.0.2.9' and net['net.interface.y268lan.config.ip6.prefix']['value'] == 64
def request(n): return json.loads((ev/f'r268-request-{n}.json').read_bytes())['configs'][0]['properties']
assert request('reject-addr-v4')['net.interface.y268lan.config.ip4.address'] == {'type': 'STRING', 'value': '999.1.2.3'}
assert request('reject-prefix-v6')['net.interface.y268lan.config.ip6.prefix'] == {'type': 'SHORT', 'value': 129}
assert request('admitted-addr-v4')['net.interface.y268lan.config.ip4.address'] == {'type': 'STRING', 'value': '192.0.2.9'}
snap = lambda t: {l for l in t.splitlines() if l.startswith('SHA ') and '/user/snapshots/' in l}
assert len(snap(text('r268-final-material.log'))) == len(snap(cap[0])) + 1
assert exits['park'] == exits['cold-material'] == exits['protected-after'] == '0'
cold = text('r268-cold-material.log').splitlines(); assert cold[0].endswith(' exited 0 false []') and len(cold) == 53
assert text('r268-protected-before.log') == text('r268-protected-after.log')
other = text('r268-other-protected-state').splitlines()
assert other[1].startswith('5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27 running 665273 ')
assert text('r268-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running'] and 'removed 13 target dirs' in text('r268-cleanup.tsv')
print('R268: malformed interface address/prefix refused with 400 and zero writes; valid address applied in NM; 2284/2284 formal tests; 52 cold-verified files; R190/R21/R208/R229 unchanged')
