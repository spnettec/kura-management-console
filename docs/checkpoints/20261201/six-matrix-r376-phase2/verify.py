"""R376 phase 2, read-only. Every dependency-closed subset of the six release packages (33) was installed and then
upgraded package by package to a successor (Core, Networking and GWT/Deployment/Wires rebuilt or re-released from the
release commits; the agent from the branch head 23508ca, a new source cohort). 32 subsets upgraded and passed their
readings after the upgrade and after a cold boot; the agent-only gateway is refused by both upgrade paths."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ORDER = 'ACNGDW'
SUBSETS = ['A'] + [('A' if a else '') + 'C' + ''.join(c for i, c in enumerate('NGDW') if mask >> i & 1) for a in (0, 1) for mask in range(16)]
SUCCESSOR = {'C': '6.0.0+api2~git20261207065049.9b62139-1', 'N': '3.0.0~git20261207065123.729c661-377', 'A': '0.1.0~r335.23508ca-1',
             'G': '3.0.0+api2~git20261206171747.e03c807-354', 'D': '2.0.0+api2~git20261206171743.a893fa5-354', 'W': '3.0.0+api2~git20261206171917.36b6aff-354'}
folders = sorted(d for d in os.listdir(ev) if re.fullmatch(r'[ACNGDW]+', d))
assert sorted(folders) == sorted(SUBSETS) and len(folders) == 33
rows = [json.loads(l) for l in open(os.path.join(ev, 'results-upgrade.jsonl')).read().splitlines() if l]
assert sorted(r['subset'] for r in rows) == sorted(SUBSETS) and len(rows) == 33
assert all(r.get('install_rc') == 0 and not r.get('error') for r in rows)
same = changed = 0
for sub in folders:
    folder = os.path.join(ev, sub)
    codes = dict(l.split('\t') for l in open(os.path.join(folder, 'exit-codes.tsv')).read().splitlines() if l)
    assert codes['install'] == '0', sub
    want = ''.join(c for c in ORDER if c in sub)
    first = json.load(open(os.path.join(folder, 'guest', 'read-install-boot.json')))
    base = first['root'].split(':')[0]
    tags = sorted({n[3:-4] for n in os.listdir(folder) if n.startswith('fw-') and n.endswith('.log')}, key=lambda t: (t != 'install-boot', t != 'upgraded', int(re.sub(r'\D', '', t) or 0)))
    assert tags[1] == ('cold-1' if sub == 'A' else 'upgraded'), (sub, tags)
    for tag in tags:
        text = open(os.path.join(folder, 'read-%s.log' % tag)).read()
        assert re.search(r'^VERDICT PASS$', text, re.M), (sub, tag, text[-300:])
        data = json.load(open(os.path.join(folder, 'guest', 'read-%s.json' % tag)))
        assert data['installed'] == want and data['audit'] == '', (sub, tag, data['installed'])
        for role in want:
            expected = SUCCESSOR[role] if (tag == 'upgraded' or tag.startswith('cold-')) and sub != 'A' else data['versions'][role]
            assert data['versions'][role] == expected, (sub, tag, role, data['versions'][role], expected)
        fw = open(os.path.join(folder, 'fw-%s.log' % tag)).read()
        failures = int(re.search(r'publication failures among the new kura\.log lines: (\d+)', fw).group(1))
        nft = int(re.search(r'nft lines (\d+)', fw).group(1))
        dev = data['root'].split(':')[0]
        if 'N' not in want:
            assert (failures, nft) == (0, 0), (sub, tag)
        elif tag.startswith('cold-'):
            if dev == base:
                same += 1
                assert (failures, nft) == (0, 361), (sub, tag, failures, nft)
            else:
                changed += 1
                assert failures >= 1 and nft == 0, (sub, tag, failures, nft)
        else:
            assert failures == 0 and nft >= 200, (sub, tag, failures, nft)
    upgrade = open(os.path.join(folder, 'upgrade.log')).read()
    if sub == 'A':
        assert codes['upgrade'] == '1'
        for needle in ('Retained native profile requires original upgrade/removal maintenance; preserve all data',):
            assert needle in upgrade, sub
    else:
        assert codes['upgrade'] == '0', sub
        assert 'dpkg --audit' not in upgrade and 'Errors were encountered' not in upgrade, sub
        if 'A' in want:
            assert 'Maintenance prepared' in upgrade and 'Maintenance APPLIED unitStarted False' in upgrade, sub
assert (same, changed) == (11, 18), (same, changed)
refusals = open(os.path.join(ev, 'attempts-fourth-A-agent-successor-or-grant', 'upgrade.log')).read()
assert 'An original local Kura grant is required for this joint source action' in refusals
analysis = open(os.path.join(ev, 'phase2-analysis.md')).read()
assert 'root device number unchanged: 11, published 11' in analysis and 'changed: 18, published 0' in analysis
env = open(os.path.join(ev, 'environment-after.txt')).read()
for needle in ('orbstack VMs: identical', 'parallels VMs: identical', 'phase-2 containers left: 0'):
    assert needle in env, needle
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R376 phase 2: 32 of the 33 subsets upgraded every package to its successor in the product order (Core, addons, '
      'agent through a retained maintenance request) and passed after the upgrade and after cold boots; the agent-only '
      'gateway is refused by both upgrade paths; with Networking a cold boot publishes exactly when the root device '
      'number is unchanged (11 of 11) and is refused when it changed (18 of 18); 8/12')
