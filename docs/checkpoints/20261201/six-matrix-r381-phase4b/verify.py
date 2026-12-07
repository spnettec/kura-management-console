"""R381 phase 4b, read-only. On each of the 33 dependency-closed subsets every package was upgraded with its
maintainer scripts interrupted (Core and the Agent after unpack; the addons with the sibling registry lock held and
the postinst giving up: half-configured), the gateway was cold-booted in that state, read, configured, read again;
a final cold boot with every package at its branch-head successor."""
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
GATED = ('C', 'D', 'N')          # an unpacked Core or a half-configured Deployment or Networking holds Kura back
folders = sorted(d for d in os.listdir(ev) if re.fullmatch(r'[ACNGDW]+', d))
assert sorted(folders) == sorted(SUBSETS) and len(folders) == 33
rows = [json.loads(l) for l in open(os.path.join(ev, 'results-interrupt.jsonl')).read().splitlines() if l]
assert sorted(r['subset'] for r in rows) == sorted(SUBSETS) and len(rows) == 33
steps = paired_boots = 0
for r in rows:
    sub = r['subset']
    assert r.get('install_rc') == 0 and not r.get('error'), sub
    want = ''.join(c for c in ORDER if c in sub)
    roles = [c for c in 'CNGDWA' if c in want and not (c == 'A' and 'C' not in want)]      # the product's order: Core, addons, Agent
    assert [s['role'] for s in r['steps']] == roles, (sub, [s['role'] for s in r['steps']])
    first = json.load(open(os.path.join(ev, sub, 'guest', 'read-install-boot.json')))
    base = first['root'].split(':')[0]
    assert first['versions'] and all(v != SUCCESSOR[k] for k, v in first['versions'].items() if k in SUCCESSOR), sub
    for step in r['steps']:
        role = step['role']
        steps += 1
        assert step.get('stop_rc') == 0 and step.get('resume_rc') == 0 and 'blocked' not in step and 'blocked_resume' not in step, (sub, role, step)
        assert step['interrupted']['verdict'] == 'PASS' and step['resumed']['verdict'] == 'PASS', (sub, role, step['interrupted']['verdict'], step['resumed']['verdict'])
        interrupted = json.load(open(os.path.join(ev, sub, 'guest', 'read-interrupted-%s.json' % role)))
        assert interrupted['audit'] and any('kura-' in line for line in interrupted['audit'].splitlines()), (sub, role)
        assert interrupted['status'][role] == ('unpacked' if role in ('C', 'A') else 'half-configured'), (sub, role, interrupted['status'][role])
        assert interrupted['installed'] == want, (sub, role, interrupted['installed'])
        if role in GATED:
            assert interrupted['kura_active'] != 'active', (sub, role, interrupted['kura_active'])       # held back by the launcher
        else:
            assert interrupted['kura_active'] == 'active', (sub, role)
        resumed = json.load(open(os.path.join(ev, sub, 'guest', 'read-resumed-%s.json' % role)))
        assert resumed['audit'] == '' and resumed['kura_active'] == 'active', (sub, role)
        log = open(os.path.join(ev, sub, 'stop-%s.log' % role)).read()
        package = {'C': 'kura-core', 'A': 'kura-management-agent', 'N': 'kura-networking', 'G': 'kura-management-ui', 'D': 'kura-deployment', 'W': 'kura-wires'}[role]
        state = 'unpacked' if role in ('C', 'A') else 'half-configured'
        assert '%s %s %s' % (package, state, SUCCESSOR[role]) in log and 'stopped as intended' in log, (sub, role, log[-300:])
        paired_boots += step.get('device_boots_resume', 0) + step.get('device_boots', 0)
    done = [s['role'] for s in r['steps']]
    for tag in [b['summary']['label'] for b in r['boots'] if b['summary']['label'].startswith('final-cold')]:
        data = json.load(open(os.path.join(ev, sub, 'guest', 'read-%s.json' % tag)))
        for role in want:
            expected = SUCCESSOR[role] if role in done else data['versions'][role]
            assert data['versions'][role] == expected, (sub, tag, role, data['versions'][role], expected)
    assert all(b['verdict'] == 'PASS' for b in r['boots']), sub
    if sub != 'A':                                          # the agent-only gateway has no Core and no firewall to publish
        assert r.get('final_paired') is True, sub
    if 'N' in want:
        last = r['boots'][-1]
        fw = open(os.path.join(ev, sub, 'fw-%s.log' % last['summary']['label'])).read()
        failures = int(re.search(r'publication failures among the new kura\.log lines: (\d+)', fw).group(1))
        nft = int(re.search(r'nft lines (\d+)', fw).group(1))
        assert (failures, nft) == (0, 361), (sub, last['summary']['label'], failures, nft)      # every package at its successor, published on a paired boot
        assert json.load(open(os.path.join(ev, sub, 'guest', 'read-%s.json' % last['summary']['label'])))['iptables_lines'] == 24, sub
assert steps == 112, steps               # every package of every subset, except an agent without Core (which cannot upgrade at all)
analysis = open(os.path.join(ev, 'phase4b-analysis.md')).read()
assert 'blocked by the root device number 0' in analysis, analysis[-300:]
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R381 phase 4b: 33 subsets; %d package upgrades interrupted in their maintainer scripts, cold-booted, read, '
      'configured and read again, every reading PASS; every final cold boot PASS with all packages at their branch-head '
      'successor and the firewall published on a paired boot; %d extra boots to pair the Root again; 8/12' % (steps, paired_boots))
