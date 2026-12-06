#!/usr/bin/env python3
"""R334: the takeover review's settle-window refusal is now diagnosable on the release set. While Kura re-processes NM
devices that appeared after it started, each refusal names the failing Kura-source step and the retry rule; the review
passes right after Kura's last interface is re-processed."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
i = text('install.log'); assert '== install done ==' in i and 'kura-management-agent installed 0.1.0~r334.b3dc4b7-1' in i and 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1' in i
assert '"result"' in text('review-before.log')
b = text('settle-boot.log'); assert 'y289 links at boot: 0' in b and 'active active' in b
p = text('settle-poll.log'); lines = p.splitlines()
first = lines[0]; assert '{"error": "UNSUPPORTED"}' in first
refusals = [l for l in lines if '"error": "UNSUPPORTED"' in l]; passed = [l for l in lines if '{"result"' in l]
assert len(refusals) == 9 and len(passed) == 1
def seconds(t): h, m, s = t.split(':'); return int(h) * 3600 + int(m) * 60 + int(s)
assert 80 <= seconds(passed[0].split()[0]) - seconds(first.split()[0]) <= 110
hint = 'Kura firewall origin: KURA_UNAVAILABLE (Kura answered this read with an error the Agent does not map, or its management bridge closed; when NM devices appeared after Kura started this is the settle window: retry for up to two minutes, the cause is in Kura\'s log))'
j = text('settle-journal.log')
assert j.splitlines()[0] == '18' and j.splitlines()[1].endswith(hint) and j.splitlines()[1].startswith('Dec 06 11:30:52')
assert '     18 Native NM handover request refused: UNSUPPORTED: registered Kura handover source unavailable (' + hint in j
k = j.split('--- Kura')[1]
assert 'Could not obtain device for y289lan4' in k and k.count('Settings iface') >= 4
assert 'active active' in text('final-state.log') and 'audit-end' in text('final-state.log')
f = text('first-pass/settle2-journal.log'); assert 'Kura firewall origin: KURA_UNAVAILABLE)' in f and f.count('KURA_UNAVAILABLE') == 18
print('R334: settle window reproduced on the release set (9 refusals over ~95 s, then pass); every refusal now names the step (Kura firewall origin: '
      'KURA_UNAVAILABLE) and the retry rule; Kura-side logging committed in kura-networking f8ee022 (bridge jar is digest-paired, not yet deployed); 5/12')
