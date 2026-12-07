"""R376 phase 1, read-only. Every dependency-closed subset of the six release packages (33) was installed in a fresh
container through the installer's steps; readings after the installation boot and after each cold boot pass; with
Networking installed, the firewall and NAT are published at a cold boot exactly when the root device number is the
one of the installation boot."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ORDER = 'ACNGDW'
SUBSETS = ['A'] + [('A' if a else '') + 'C' + ''.join(c for i, c in enumerate('NGDW') if mask >> i & 1) for a in (0, 1) for mask in range(16)]
folders = sorted(d for d in os.listdir(ev) if re.fullmatch(r'[ACNGDW]+', d))
assert sorted(folders) == sorted(SUBSETS) and len(folders) == 33
rows = [json.loads(l) for l in open(os.path.join(ev, 'results.jsonl')).read().splitlines() if l]
assert sorted(r['subset'] for r in rows) == sorted(SUBSETS) and all(r.get('install_rc') == 0 and not r.get('error') for r in rows)
same = changed = 0
for sub in folders:
    folder = os.path.join(ev, sub)
    codes = dict(l.split('\t') for l in open(os.path.join(folder, 'exit-codes.tsv')).read().splitlines() if l)
    assert codes['install'] == '0', sub
    want = ''.join(c for c in ORDER if c in sub)
    first = json.load(open(os.path.join(folder, 'guest', 'read-install-boot.json')))
    base = first['root'].split(':')[0]
    tags = sorted({n[3:-4] for n in os.listdir(folder) if n.startswith('fw-') and n.endswith('.log')}, key=lambda t: (t != 'install-boot', int(re.sub(r'\D', '', t) or 0)))
    for tag in tags:
        text = open(os.path.join(folder, 'read-%s.log' % tag)).read()
        assert re.search(r'^VERDICT PASS$', text, re.M), (sub, tag, text[-300:])
        data = json.load(open(os.path.join(folder, 'guest', 'read-%s.json' % tag)))
        assert data['installed'] == want and data['audit'] == '' and data['expect'] == want, (sub, tag, data['installed'])
        assert sorted(data['sibling_dirs']) == sorted({'N': 'networking', 'G': 'management-ui', 'D': 'deployment', 'W': 'wires'}[c] for c in sub if c in 'NGDW'), (sub, tag)
        if 'A' in want:
            assert data['agent_active'] == 'active', (sub, tag)
        if 'C' in want:
            assert data['kura_active'] == 'active' and not any(data['sibling_bundles_not_active'].values()), (sub, tag)
            for role, state in data['probes'].items():
                assert state == (200 if role in want else 404) or (role == 'G' and role in want and state == 302), (sub, tag, role, state)
            main = open(os.path.join(folder, 'main-%s.log' % tag)).read()
            assert 'Java Main ' in main and 'Recovery HTTPS 200' in main, (sub, tag)
        fw = open(os.path.join(folder, 'fw-%s.log' % tag)).read()
        failures = int(re.search(r'publication failures among the new kura\.log lines: (\d+)', fw).group(1))
        nft = int(re.search(r'nft lines (\d+)', fw).group(1))
        dev = data['root'].split(':')[0]
        if 'N' not in want:
            assert (failures, nft) == (0, 0), (sub, tag, failures, nft)
        elif tag == 'install-boot':
            assert dev == base and failures == 0 and nft >= 200, (sub, tag, failures, nft)
        elif dev == base:
            same += 1
            assert (failures, nft) == (0, 361), (sub, tag, failures, nft)
        else:
            changed += 1
            assert failures >= 1 and nft == 0, (sub, tag, failures, nft)
    if tags != ['install-boot']:
        assert tags[1] == 'cold-1'
assert (same, changed) == (11, 19), (same, changed)
env = open(os.path.join(ev, 'environment-after.txt')).read()
for needle in ('docker containers: identical', 'orbstack VMs: identical', 'parallels VMs: identical', 'matrix containers left: 0', 'Root 246:12555351', 'Root 96:257'):
    assert needle in env, needle
analysis = open(os.path.join(ev, 'phase1-analysis.md')).read()
assert 'root device number **the same** as the installation boot: 11 cold boots, published 11, refused 0' in analysis
assert 'root device number **changed**: 19 cold boots, published 0, refused 19' in analysis
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R376 phase 1: all 33 dependency-closed subsets of the six release packages install and pass their readings at '
      'the installation boot and after cold boots; with Networking, a cold boot publishes the firewall and NAT exactly '
      'when the root device number is unchanged (11 of 11) and is refused when it changed (19 of 19); 8/12')
