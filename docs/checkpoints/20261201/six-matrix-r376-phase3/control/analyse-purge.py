#!/usr/bin/env python3
# R376 phase 3 analysis (read-only): per subset and package — purge, cold boot without it, reading, reinstall, reading.
import json
import pathlib
import re

ev = pathlib.Path(__file__).resolve().parents[1] / 'evidence' / 'phase3'
text = ['# R376 phase 3: each package of the subset purged on its own (the others stay), a cold boot without it, then installed again', '',
        '| subset | install | package | purge | reading without it | reinstall | reading after the reinstall | note |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
count = {'packages': 0, 'purged': 0, 'reinstalled': 0, 'readings': 0, 'pass': 0}
for folder in sorted(ev.iterdir()):
    if not folder.is_dir() or not re.fullmatch(r'[ACNGDW]+', folder.name) or not (folder / 'exit-codes.tsv').exists():
        continue
    sub = folder.name
    codes = dict(l.split('\t') for l in (folder / 'exit-codes.tsv').read_text().splitlines() if l)
    result = next((json.loads(l) for l in (ev / 'results-purge.jsonl').read_text().splitlines() if l and json.loads(l)['subset'] == sub), None)
    for step in (result or {}).get('steps', []):
        role = step['role']; count['packages'] += 1
        def verdict(key):
            b = step.get(key)
            if not b:
                return '—'
            count['readings'] += 1
            count['pass'] += b['verdict'].startswith('PASS')
            return b['verdict'][:70]
        note = ''
        log = folder / ('purge-%s.log' % role)
        if log.exists() and step.get('purge_rc'):
            note = 'refused: ' + (re.search(r'(RuntimeError|dpkg: error|Error|refused)[^\n]*', log.read_text()) or re.search(r'[^\n]*error[^\n]*', log.read_text(), re.I) or ['(see log)'])[0][:110] if (re.search(r'(RuntimeError|dpkg: error|Error|refused)[^\n]*', log.read_text()) or re.search(r'[^\n]*error[^\n]*', log.read_text(), re.I)) else '(see log)'
        if step.get('purge_rc') == 0:
            count['purged'] += 1
        if step.get('reinstall_rc') == 0:
            count['reinstalled'] += 1
        text.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (sub, codes.get('install'), role, step.get('purge_rc'), verdict('purged'), step.get('reinstall_rc'), verdict('reinstalled'), note))
    boots = [(b['summary'] or {}).get('root') for b in (result or {}).get('boots', []) if 'install-boot' not in [b['summary']['label']] and not b['summary']['label'].startswith(('purged-', 'reinstalled-'))]
    final = [b['verdict'][:50] for b in (result or {}).get('boots', []) if b['summary']['label'].startswith('final-cold')]
    text.append('| %s | %s | final cold boot | | | | %s | %s |' % (sub, codes.get('install'), '<br>'.join(final), ' '.join(boots)))
text += ['', '## Totals: %d package steps; purged %d; reinstalled %d; readings %d of which PASS %d' % (count['packages'], count['purged'], count['reinstalled'], count['readings'], count['pass']), '']
(ev / 'phase3-analysis.md').write_text('\n'.join(text))
print(text[-2])
