#!/usr/bin/env python3
"""R333: six sibling packages on the release set: the unpacked state (files on disk, postinst not run) survives a
same-Root cold boot while Core defers the bundles; dpkg --configure completes it; an in-place downgrade back to the
original deb succeeds with identical payload."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
pk = {'triton': 'kura-triton', 'yofc-runtime': 'kura-yofc-runtime', 'camel': 'kura-camel', 'opcua': 'kura-opcua', 'cloud': 'kura-cloud', 'container': 'kura-container'}
for n, pkg in pk.items():
    b = text(f'{n}-baseline.log'); assert 'successor is newer' in b and 'seed payload' in b, n
    u = text(f'{n}-unpack.log')
    for needle in (f'Unpacking {pkg} (', 'payload on disk identical to the configured package', 'registry entry absent', 'original records unchanged',
                   f'launcher deferred {n} (', f'{pkg} install ok unpacked', 'Agent APPLIED READY'):
        assert needle in u, (n, needle)
    c = text(f'{n}-cold-check.log')
    for needle in ('payload unchanged across the cold boot', f'launcher still deferring {n} after the cold boot', 'Agent APPLIED READY', f'{pkg} install ok unpacked'):
        assert needle in c, (n, needle)
    g = text(f'{n}-configure.log')
    for needle in ('dpkg-configure=0', 'payload identical after configure', 'Agent APPLIED READY'):
        assert needle in g, (n, needle)
    d = text(f'{n}-downgrade.log')
    for needle in ('downgrade-dpkg=0', 'payload identical to the original package after downgrade', 'Agent APPLIED READY', f'warning: downgrading {pkg} ('):
        assert needle in d, (n, needle)
    for ph in ('unpacked-main', 'cold-main', 'configured-main', 'downgraded-main'):
        assert 'Recovery HTTPS 200' in text(f'{n}-{ph}.log'), (n, ph)
rows = [l.split('\t') for l in text('exit-codes.tsv').splitlines() if l.strip()]
cycles = [rc for label, rc in rows if any(label.startswith(n + '-') for n in pk)]
assert len(cycles) >= 66 and all(rc == '0' for rc in cycles), [r for r in rows if r[1] != '0']
assert all(rc == '0' for _, rc in rows)
f = text('final-state.log'); assert f.count(' installed ') == 6 and 'audit-end' in f and 'active active' in f
assert text('park-state.txt').strip() == 'exited 0' and 'orb-list-unchanged' in text('lists-after')
assert 'strange_darwin' in text('lists-after')  # an unrelated host container present before this round; nothing of this round stays running
print('R333: six sibling packages: unpacked -> same-Root cold boot (Core defers the bundles) -> dpkg --configure -> in-place downgrade to the original deb; 66 cycle labels pass; 5/12')
