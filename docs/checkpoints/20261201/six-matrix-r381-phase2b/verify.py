"""R381 phase 2b, read-only. Every dependency-closed subset of the six release packages (33) was installed from the
release set and then upgraded to successors built from the branch heads: Core 1a23894 (R379), Networking 5f8d68f
(R380), the Agent 23508ca (the R335 package), GWT/Deployment/Wires the R354 successors of their branch heads (the
release tag commits). 32 subsets upgraded and passed their readings with every package at its branch-head version; the
agent-only gateway is refused by both upgrade paths (known since R377). With Networking (16 subsets): the rules were
in effect after the upgrade; on a cold boot with the installation boot's root device number they were published again
(9 of 9); on one with another number the gateway was left closed by the R380 fallback (7 of 7)."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ORDER = 'ACNGDW'
SUBSETS = ['A'] + [('A' if a else '') + 'C' + ''.join(c for i, c in enumerate('NGDW') if mask >> i & 1) for a in (0, 1) for mask in range(16)]
SUCCESSOR = {'C': '6.0.0+api2~git20261207121054.1a23894-1', 'N': '3.0.0~git20261207142943.5f8d68f-380', 'A': '0.1.0~r335.23508ca-1',
             'G': '3.0.0+api2~git20261206171747.e03c807-354', 'D': '2.0.0+api2~git20261206171743.a893fa5-354', 'W': '3.0.0+api2~git20261206171917.36b6aff-354'}
folders = sorted(d for d in os.listdir(ev) if re.fullmatch(r'[ACNGDW]+', d))
assert sorted(folders) == sorted(SUBSETS) and len(folders) == 33
rows = [json.loads(l) for l in open(os.path.join(ev, 'results-upgrade.jsonl')).read().splitlines() if l]
assert sorted(r['subset'] for r in rows) == sorted(SUBSETS) and len(rows) == 33
assert all(r.get('install_rc') == 0 and not r.get('error') for r in rows)
same = closed = paired_again = stayed_closed = 0
for sub in folders:
    folder = os.path.join(ev, sub)
    codes = dict(l.split('\t') for l in open(os.path.join(folder, 'exit-codes.tsv')).read().splitlines() if l)
    assert codes['install'] == '0', sub
    want = ''.join(c for c in ORDER if c in sub)
    first = json.load(open(os.path.join(folder, 'guest', 'read-install-boot.json')))
    base = first['root'].split(':')[0]
    tags = sorted({n[3:-4] for n in os.listdir(folder) if n.startswith('fw-') and n.endswith('.log')},
                  key=lambda t: (t != 'install-boot', t != 'upgraded', t == 'cold-paired', int(re.sub(r'\D', '', t) or 0)))
    assert tags[1] == ('cold-1' if sub == 'A' else 'upgraded'), (sub, tags)
    result = next(r for r in rows if r['subset'] == sub)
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
        elif tag in ('install-boot', 'upgraded'):
            assert failures == 0 and nft >= 200, (sub, tag, failures, nft)             # the rules stayed in effect through the upgrade
        elif tag == 'cold-1' and dev == base:
            same += 1
            assert (failures, nft) == (0, 361), (sub, tag, failures, nft)
        elif tag == 'cold-1':
            closed += 1
            assert failures >= 1 and nft == 29 and data['iptables_lines'] == 8, (sub, tag, failures, nft, data['iptables_lines'])   # the R380 closed fallback
        elif dev == base:
            paired_again += 1                       # the driver booted again until the Root paired: published, as on the first kind of boot
            assert nft == 361 and data['iptables_lines'] == 24, (sub, tag, nft, data['iptables_lines'])
        else:
            stayed_closed += 1
            assert nft == 29 and data['iptables_lines'] == 8, (sub, tag, nft, data['iptables_lines'])
    upgrade = open(os.path.join(folder, 'upgrade.log')).read()
    if sub == 'A':
        assert codes['upgrade'] == '1' and 'upgrade_rc' in result
        assert 'Retained native profile requires original upgrade/removal maintenance; preserve all data' in upgrade, sub
    else:
        assert codes['upgrade'] == '0' and 'upgrade_rc' not in result, sub
assert (same, closed) == (9, 7), (same, closed)
assert sum(len([t for t in os.listdir(os.path.join(ev, s)) if t.startswith('fw-cold-paired')]) for s in folders) == 7
for line in open(os.path.join(ev, 'successors.tsv')).read().splitlines():
    role, digest, repo, rev, where, tag, source = line.split('\t')
    assert where == 'branch-head', line
analysis = open(os.path.join(ev, 'phase2b-analysis.md')).read()
assert 'root device number unchanged: 9, published 9' in analysis and 'changed: 7, published 0, closed 7' in analysis
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R381 phase 2b: 33 subsets installed; 32 upgraded to the branch-head successors with every reading PASS and every '
      'package at its branch-head version; the agent-only gateway refused by both paths; with Networking 9 of 9 paired '
      'cold boots published and 7 of 7 others were left closed by the R380 fallback (%d paired again later, %d did not '
      'within six boots under three parallel workers); 8/12' % (paired_again, stayed_closed))
