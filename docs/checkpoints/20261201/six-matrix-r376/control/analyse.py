#!/usr/bin/env python3
# R376 phase 1 analysis (read-only): one line per subset and boot from the recorded logs.
import json
import pathlib
import re
import sys

ev = pathlib.Path(__file__).resolve().parents[1] / 'evidence'
rows, boots = [], []
for folder in sorted(ev.iterdir()):
    if not folder.is_dir() or not re.fullmatch(r'[ACNGDW]+', folder.name) or not (folder / 'exit-codes.tsv').exists():
        continue
    sub = folder.name
    codes = dict(l.split('\t') for l in (folder / 'exit-codes.tsv').read_text().splitlines() if l)
    data = json.loads((folder / 'guest' / 'read-install-boot.json').read_text())
    base = data['root'].split(':')[0]
    install_fw = (folder / 'fw-install-boot.log').read_text()
    tags = sorted({p.name[3:-4] for p in folder.glob('fw-*.log')}, key=lambda t: (t != 'install-boot', int(re.sub(r'\D', '', t) or 0)))
    lines = []
    for tag in tags:
        read = folder / ('read-%s.log' % tag)
        verdict = re.search(r'^VERDICT (.*)$', read.read_text(), re.M).group(1)
        r = json.loads((folder / 'guest' / ('read-%s.json' % tag)).read_text())
        fw = (folder / ('fw-%s.log' % tag)).read_text()
        failures = int(re.search(r'publication failures among the new kura\.log lines: (\d+)', fw).group(1))
        completions = int(re.search(r'completions among the new kura\.log lines: (\d+)', fw).group(1))
        nft = int(re.search(r'nft lines (\d+)', fw).group(1))
        dev = r['root'].split(':')[0]
        if 'N' in sub:
            if tag == 'install-boot':
                outcome = 'published' if failures == 0 and nft >= 200 else ('refused' if failures else 'not yet complete at the reading')
            else:
                outcome = 'published' if (failures == 0 and nft == 361) else ('refused' if failures and nft == 0 else 'unexpected: failures %d nft %d' % (failures, nft))
        else:
            outcome = 'no Networking: nothing published' if nft == 0 and failures == 0 else 'unexpected: nft %d' % nft
        same = dev == base
        lines.append((tag, dev, 'same' if same else 'CHANGED', verdict, failures, completions, nft, outcome))
        if tag != 'install-boot' and 'N' in sub:
            boots.append((sub, tag, same, outcome))
        main = (folder / ('main-%s.log' % tag)).read_text()
        assert verdict.startswith('PASS'), (sub, tag, verdict)
        if 'C' in sub:
            assert 'Java Main ' in main and 'Recovery HTTPS 200' in main, (sub, tag)
    rows.append((sub, codes.get('install'), len(tags), lines, data['installed'], data.get('bundles'), data.get('sibling_bundle_count'), data.get('probes'), sorted(data.get('resolved_bundles', []))))
text = ['# R376 phase 1: first install of every dependency-closed subset, readings after the installation boot and after each cold boot',
        '', 'Columns per boot: root device (same as in the installation boot, or CHANGED), verdict, publication failures / completions in the new Kura log lines, nft lines, outcome.', '',
        '| subset | install | boots | installed set | bundles | REST probes | per boot (tag: device, verdict, failures/completions, nft lines, outcome) |', '| --- | --- | --- | --- | --- | --- | --- |']
for sub, rc, n, lines, installed, bundles, count, probes, resolved in rows:
    per = ['%s: %s %s %d/%d nft %d %s' % (tag, same, verdict, f, c, nft, out) for tag, dev, same, verdict, f, c, nft, out in lines]
    text.append('| %s | %s | %d | %s | %s | %s | %s |' % (sub, rc, n, installed, bundles, json.dumps(probes, sort_keys=True) if probes else '-', '<br>'.join(per)))
same = [b for b in boots if b[2]]
changed = [b for b in boots if not b[2]]
pub = lambda group: sum(1 for b in group if b[3] == 'published')
text += ['', '## Cold boots of the subsets that include Networking (%d)' % len(boots),
         '- root device number **the same** as the installation boot: %d cold boots, published %d, refused %d' % (len(same), pub(same), len(same) - pub(same)),
         '- root device number **changed**: %d cold boots, published %d, refused %d' % (len(changed), pub(changed), len(changed) - pub(changed)),
         '- any other outcome: %s' % [b for b in boots if b[3] not in ('published', 'refused')], '',
         'A refused boot is the R374 mechanism: the publication Root scope includes the root device number. The driver repeats a cold boot (at most twice) when the device number changed, so changed boots are over-represented.', '',
         '## Subsets without Networking (%d): nothing is published in any boot (nft 0 lines, 0 failures)' % sum(1 for r in rows if 'N' not in r[0]), '',
         '## Installation boots: %d; published at the reading %d, not yet complete at the reading %d, refused %d' % (
             len(rows), sum(1 for r in rows for l in r[3] if l[0] == 'install-boot' and l[7] == 'published'),
             sum(1 for r in rows for l in r[3] if l[0] == 'install-boot' and l[7].startswith('not yet')), sum(1 for r in rows for l in r[3] if l[0] == 'install-boot' and l[7] == 'refused')), '']
out = ev / 'phase1-analysis.md'
out.write_text('\n'.join(text))
print('\n'.join(text[4 + len(rows):]))
print('subsets', len(rows), 'install rc values', sorted({str(r[1]) for r in rows}))
