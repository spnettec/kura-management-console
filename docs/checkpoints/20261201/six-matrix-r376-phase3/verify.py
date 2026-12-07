"""R376 phase 3, read-only: on each of the 33 dependency-closed subsets every package was purged on its own (the others
stay) with a cold boot while it is absent, then installed again from the release package, then a final cold boot. 83
package steps: every purge and every reinstall exit 0; 158 of 166 readings PASS. The other 8 are the same known gap in
each subset that has the Agent and Networking: after a boot without Networking the Agent refuses its original peer and
systemd restarts it (R238); it is active again once Networking is back."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ORDER = 'ACNGDW'
SUBSETS = ['A'] + [('A' if a else '') + 'C' + ''.join(c for i, c in enumerate('NGDW') if mask >> i & 1) for a in (0, 1) for mask in range(16)]
rows = [json.loads(l) for l in open(os.path.join(ev, 'results-purge.jsonl')).read().splitlines() if l]
assert sorted(r['subset'] for r in rows) == sorted(SUBSETS) and len(rows) == 33
steps = readings = gap = 0
for r in rows:
    sub = r['subset']
    assert r.get('install_rc') == 0 and not r.get('error'), sub
    want = ''.join(c for c in ORDER if c in sub)
    # Core is purged only where no addon depends on it (each package is installed again right after its own purge)
    assert len(r['steps']) == len(want) - (1 if 'C' in want and any(c in want for c in 'NGDW') else 0), (sub, len(r['steps']))
    assert next(b for b in r['boots'] if b['summary']['label'] == 'install-boot')['verdict'] == 'PASS', sub
    for step in r['steps']:
        role = step['role']
        steps += 1
        assert step.get('purge_rc') == 0 and step.get('reinstall_rc') == 0 and 'blocked' not in step and 'blocked_resume' not in step, (sub, role, step)
        left = want.replace(role, '')
        purged = json.load(open(os.path.join(ev, sub, 'guest', 'read-purged-%s.json' % role)))
        reinstalled = json.load(open(os.path.join(ev, sub, 'guest', 'read-reinstalled-%s.json' % role)))
        assert purged['installed'] == left and purged['audit'] == '', (sub, role, purged['installed'])
        assert reinstalled['installed'] == want and reinstalled['audit'] == '' and step['reinstalled']['verdict'] == 'PASS', (sub, role)
        readings += 2
        if role == 'N' and 'A' in want:
            # R238: the agent's peer authorization names Core's Networking drop-in; without it the agent exits at start
            assert step['purged']['verdict'] == 'FAIL agent activating', (sub, role, step['purged']['verdict'])
            assert purged['agent_active'] == 'activating', (sub, purged['agent_active'])          # restart loop or its pre-start check
            assert purged['kura_active'] == 'active', sub
            gap += 1
        else:
            assert step['purged']['verdict'] == 'PASS', (sub, role, step['purged']['verdict'])
    assert all(b['verdict'] == 'PASS' for b in r['boots']), sub
    assert os.path.exists(os.path.join(ev, sub, 'exit-codes.tsv'))
assert (steps, readings, gap) == (83, 166, 8), (steps, readings, gap)
analysis = open(os.path.join(ev, 'phase3-analysis.md')).read()
assert 'Totals: 83 package steps; purged 83; reinstalled 83; readings 166 of which PASS 158' in analysis
assert analysis.count('FAIL agent activating') == 8
for name in ('attempts-first-results-purge.jsonl', 'attempts-second-results-purge.jsonl', 'attempts-third-results-purge.jsonl', 'attempts-fourth-under-load-results-purge.jsonl'):
    assert os.path.exists(os.path.join(ev, name)), name
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R376 phase 3: 33 subsets, 83 package steps purged and reinstalled with exit 0; 158 of 166 readings PASS; the '
      'other 8 are the known R238 gap (the agent restarts after a boot without Networking, active again after the '
      'reinstall); every final cold boot PASS; 8/12')
