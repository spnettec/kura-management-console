#!/usr/bin/env python3
# R381 phase 4b analysis (read-only): one line per subset and package — the interrupted state after a cold boot, the
# resume, the readings — and the firewall outcome of the final cold boot (every package at its successor).
import json
import pathlib
import re

ev = pathlib.Path(__file__).resolve().parents[1] / 'evidence' / 'phase4b'
rows, finals = [], []
for folder in sorted(ev.iterdir()):
    if not folder.is_dir() or not re.fullmatch(r'[ACNGDW]+', folder.name) or not (folder / 'exit-codes.tsv').exists():
        continue
    sub = folder.name
    codes = dict(l.split('\t') for l in (folder / 'exit-codes.tsv').read_text().splitlines() if l)
    result = next((json.loads(l) for l in (ev / 'results-interrupt.jsonl').read_text().splitlines() if l and json.loads(l)['subset'] == sub), None)
    for step in (result or {}).get('steps', []):
        role = step['role']
        def verdict(key):
            b = step.get(key)
            return '—' if not b else b['verdict'][:60]
        note = step.get('blocked') or step.get('blocked_resume') or ''
        log = folder / ('stop-%s.log' % role)
        status = ''
        if log.exists():
            m = re.search(r'dpkg exit (\d+); \S+ (\S+) (\S+)', log.read_text())
            status = '%s %s' % (m.group(2), m.group(3).rsplit('-', 1)[-1]) if m else '(see log)'
        rows.append((sub, role, step.get('method'), codes.get('stop-' + role), status, verdict('interrupted'), codes.get('resume-' + role), verdict('resumed'), note[:70]))
    boots = [(b['summary'] or {}).get('root') for b in (result or {}).get('boots', [])]
    finals.append((sub, result.get('final_boot_closed_first') if result else None, result.get('final_paired') if result else None, [b['verdict'][:50] for b in (result or {}).get('boots', [])], result.get('error', '') if result else 'no result'))

text = ['# R381 phase 4b: each package of the subset upgraded with its maintainer scripts interrupted, a cold boot in that state, then configured', '',
        '| subset | package | method | stop exit | state reached | reading in the interrupted state | resume exit | reading after the resume | note |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
for r in rows:
    text.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % r)
text += ['', '## Final cold boot of each subset (every package at its successor)', '', '| subset | first final boot closed | paired at the end | readings | error |', '| --- | --- | --- | --- | --- |']
for f in finals:
    text.append('| %s | %s | %s | %s | %s |' % f)
steps = len(rows)
stopped = sum(1 for r in rows if r[3] == '0')
interrupted_pass = sum(1 for r in rows if r[5].startswith('PASS'))
resumed = sum(1 for r in rows if r[6] == '0')
resumed_pass = sum(1 for r in rows if r[7].startswith('PASS'))
blocked = sum(1 for r in rows if r[8])
text += ['', '## Totals: %d package steps; stopped as intended %d (reading PASS %d); resumed %d (reading PASS %d); blocked by the root device number %d' % (steps, stopped, interrupted_pass, resumed, resumed_pass, blocked), '']
(ev / 'phase4b-analysis.md').write_text('\n'.join(text))
print(text[-2])
for f in finals:
    print(f[0], 'closed-first', f[1], 'paired', f[2], f[3], f[4][:80])
