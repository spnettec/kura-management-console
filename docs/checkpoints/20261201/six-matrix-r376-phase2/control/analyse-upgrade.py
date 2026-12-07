#!/usr/bin/env python3
# R376 phase 2 analysis (read-only): one line per subset — install, upgrade, versions before and after, verdicts,
# firewall outcome of every cold boot against the root device number of the installation boot.
import json
import pathlib
import re

ev = pathlib.Path(__file__).resolve().parents[1] / 'evidence' / 'phase2'
rows, boots = [], []
for folder in sorted(ev.iterdir()):
    if not folder.is_dir() or not re.fullmatch(r'[ACNGDW]+', folder.name) or not (folder / 'exit-codes.tsv').exists():
        continue
    sub = folder.name
    codes = dict(l.split('\t') for l in (folder / 'exit-codes.tsv').read_text().splitlines() if l)
    first = json.loads((folder / 'guest' / 'read-install-boot.json').read_text())
    base = first['root'].split(':')[0]
    tags = sorted({p.name[3:-4] for p in folder.glob('fw-*.log')}, key=lambda t: (t != 'install-boot', t != 'upgraded', int(re.sub(r'\D', '', t) or 0)))
    lines = []
    for tag in tags:
        verdict = re.search(r'^VERDICT (.*)$', (folder / ('read-%s.log' % tag)).read_text(), re.M).group(1)
        r = json.loads((folder / 'guest' / ('read-%s.json' % tag)).read_text())
        fw = (folder / ('fw-%s.log' % tag)).read_text()
        failures = int(re.search(r'publication failures among the new kura\.log lines: (\d+)', fw).group(1))
        nft = int(re.search(r'nft lines (\d+)', fw).group(1))
        dev = r['root'].split(':')[0]
        if 'N' not in sub:
            outcome = 'no Networking' if nft == 0 else 'unexpected nft %d' % nft
        elif tag == 'install-boot':
            outcome = 'published' if failures == 0 and nft >= 200 else ('refused' if failures else 'incomplete at the reading')
        elif dev == base:
            outcome = 'published' if (failures == 0 and nft == 361) else 'unexpected: failures %d nft %d' % (failures, nft)
        else:
            outcome = 'refused (root device changed)' if failures and nft == 0 else 'unexpected: failures %d nft %d' % (failures, nft)
        versions = r['versions']
        lines.append((tag, dev, verdict, failures, nft, outcome, versions))
        if tag not in ('install-boot', 'upgraded') and 'N' in sub:
            boots.append((dev == base, outcome))
    upgrade_log = (folder / 'upgrade.log').read_text() if (folder / 'upgrade.log').exists() else ''
    rows.append((sub, codes.get('install'), codes.get('upgrade'), lines, upgrade_log))

text = ['# R376 phase 2: every package of each subset upgraded to its same-source successor', '',
        '| subset | install | upgrade | versions at the installation boot → after the upgrade | readings |', '| --- | --- | --- | --- | --- |']
for sub, ins, up, lines, log in rows:
    v0 = lines[0][6]; v1 = next((l[6] for l in lines if l[0] == 'upgraded'), {})
    ver = ' → '.join('%s %s' % (k, v0[k].rsplit('~', 1)[-1][-22:]) for k in sorted(v0)) + '  ⇒  ' + ', '.join('%s %s' % (k, v1[k].rsplit('~', 1)[-1][-22:]) for k in sorted(v1))
    per = ['%s: %s %s' % (tag, verdict, out) for tag, dev, verdict, failures, nft, out, versions in lines]
    text.append('| %s | %s | %s | %s | %s |' % (sub, ins, up, ver, '<br>'.join(per)))
same = [b for b in boots if b[0]]; changed = [b for b in boots if not b[0]]
pub = lambda g: sum(1 for b in g if b[1] == 'published')
text += ['', '## Cold boots after the upgrade, subsets with Networking (%d)' % len(boots),
         '- root device number unchanged: %d, published %d' % (len(same), pub(same)), '- changed: %d, published %d (the rest refused as in R374)' % (len(changed), pub(changed)),
         '- unexpected outcomes: %s' % [b for b in boots if not b[1].startswith(('published', 'refused'))], '',
         '## Upgrade exit codes: %s' % sorted({str(r[2]) for r in rows}), '']
(ev / 'phase2-analysis.md').write_text('\n'.join(text))
print('\n'.join(text[4 + len(rows):]))
for sub, ins, up, lines, log in rows:
    print(sub, 'install', ins, 'upgrade', up, [(l[0], l[2][:40], l[5]) for l in lines])
