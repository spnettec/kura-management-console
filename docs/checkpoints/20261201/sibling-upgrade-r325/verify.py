#!/usr/bin/env python3
"""R325: six sibling packages upgrade in place to successors built from the same commit (newer qualifier):
dpkg -i exit 0, same payload paths/links (only JAR bytes differ: build timestamps), registry and originals unchanged, legal Main, no deferral after a cold boot."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
for n in ['triton', 'yofc-runtime', 'camel', 'opcua', 'cloud', 'container']:
    b = text(f'{n}-baseline.log'); assert 'successor version is greater' in b and 'old payload:' in b, n
    u = text(f'{n}-upgrade.log')
    for needle in ('same-root-successor-dpkg-install=0', 'same payload paths and links', 'original records unchanged', 'Agent APPLIED READY'):
        assert needle in u, (n, needle)
    assert ' over (' in u and u.index(' over (') < u.index('Setting up'), n
    for line in u.splitlines():
        if line.startswith('  /'): assert line.rstrip().endswith('.jar'), (n, line)
    assert text(f'{n}-upgraded-main.log').count('Recovery HTTPS 200') == 1 and 'Java Main' in text(f'{n}-upgraded-main.log'), n
rows = [l.split('\t') for l in text('exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 32 and all(r[1] == '0' for r in rows), rows
f = text('cold-final-state.log')
assert f.count(' installed ') == 6 and 'audit-end' in f and f.count('originals unchanged') == 6 and 'Root 1048759:13636433' in f
assert '-325' in f and 'deferring=0' in text('cold-boot-launcher.log')
assert text('park-state.txt').strip() == 'exited 0' and text('lists-after').count('unchanged') == 2
print('R325: six sibling packages upgraded in place to same-commit successors (dpkg exit 0, payload paths identical, JAR bytes differ only by build, originals and registry unchanged, legal Main, no deferral after cold boot); 5/12')
