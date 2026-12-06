#!/usr/bin/env python3
"""R324: for six sibling packages, dpkg -i interrupted in postinst (registry-lock timeout -> half-configured) survives a
same-Root cold boot; Core's launcher defers the sibling's bundles; dpkg --configure resumes with exit 0 and identical payload."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
pk = {'triton': 'kura-triton', 'yofc-runtime': 'kura-yofc-runtime', 'camel': 'kura-camel', 'opcua': 'kura-opcua', 'cloud': 'kura-cloud', 'container': 'kura-container'}
for n, pkg in pk.items():
    t = text(f'{n}-install-interrupt.log')
    assert 'installed-direct-install-held-lock=1 status=install ok half-configured' in t and f'Unpacking {pkg} (' in t, n
    assert 'post-installation script subprocess returned error exit status 1' in t, n
    v = text(f'{n}-install-verify.log')
    assert 'payload on disk identical to the configured package; registry entry absent' in v and 'Agent APPLIED READY' in v, n
    assert f'{pkg} install ok half-configured' in v and 'Audit-rows=4' in v, n
    c = text(f'{n}-install-cold-check.log')
    for needle in ('Kura active with the sibling not configured and not registered', f"Debian sibling '{n}' is not configured; deferring its bundles", 'Agent APPLIED READY'):
        assert needle in c, (n, needle)
    assert 'Recovery HTTPS 200' in text(f'{n}-install-cold-main.log') and 'Java Main' in text(f'{n}-install-cold-main.log'), n
    r = text(f'{n}-install-resume.log')
    for needle in ('same-root-dpkg-configure=0', 'payload identical after configure', 'Agent APPLIED READY'):
        assert needle in r, (n, needle)
    assert 'Recovery HTTPS 200' in text(f'{n}-install-resumed-main.log'), n
rows = [l.split('\t') for l in text('exit-codes.tsv').splitlines() if l.strip()]
assert len([r for r in rows if '-install-' in r[0]]) == 42 and all(rc == '0' for _, rc in rows), rows
f = text('install-final-state.log'); assert f.count('payload identical') == 6 and 'audit-end' in f and 'Root 1048759:13636433' in f
assert text('install-park-state.txt').strip() == 'exited 0' and text('install-lists-after').count('unchanged') == 2
print('R324: six sibling packages: dpkg -i interrupted in postinst (half-configured) -> same-Root cold boot with Core deferring the sibling bundles -> dpkg --configure exit 0, payload identical; 5/12')
