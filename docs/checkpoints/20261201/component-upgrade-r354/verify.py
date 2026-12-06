#!/usr/bin/env python3
"""R354: on the release set, GWT, Deployment, Wires and Position were each upgraded in place to a same-commit
successor and survived a cold boot afterwards. Read-only: reads the recorded logs and the lists copied out of
the guest."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:13966159'
PACKAGES = {'management-ui': ('kura-management-ui', 'e03c80742607', '8 of 9'),
            'deployment': ('kura-deployment', 'a893fa5dfc', '7 of 11'),
            'wires': ('kura-wires', '36b6aff110', '4 of 16'),
            'position': ('kura-position', '9a6c0ea2f8', '4 of 7')}


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


codes = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line.strip()]
not_ok = {(label, rc) for label, rc in codes if rc != '0'}
assert not_ok == {('build-kura-wires-offline-retained-first', '1'), ('staged-digests-recheck-2', '1'),
                  ('staged-digests-recheck', '0-but-wrong-filename-for-gwt-check-failed'), ('container-removed', '2')}, not_ok
passed = [label for label, rc in codes if rc == '0']

for name, (pkg, revision, identical) in PACKAGES.items():
    for step in ['stage', 'baseline', 'upgrade', 'upgraded-main']:
        assert passed.count('%s-%s' % (name, step)) == 1, (name, step)
    assert log('build-%s-revision' % pkg).strip().startswith(revision), (pkg, log('build-%s-revision' % pkg))
    assert 'BUILD SUCCESS' in log('build-%s-offline.log' % pkg)
    assert 'staged' in log(name + '-stage.log')
    baseline = log(name + '-baseline.log')
    assert 'successor version is greater' in baseline and 'old payload:' in baseline
    upgrade = log(name + '-upgrade.log')
    for needle in ['same-root-successor-dpkg-install=0', 'registry entries unchanged', 'same payload paths and links',
                   'original records unchanged', 'Agent APPLIED READY', 'byte-identical files ' + identical + '; differing:',
                   ' over (']:
        assert needle in upgrade, (name, needle)
    head, _, tail = upgrade.partition('byte-identical files')
    differing = [l.strip() for l in tail.splitlines() if l.startswith('  /')]
    assert differing and all(l.endswith('.jar') for l in differing), (name, differing)
    assert upgrade.rstrip().splitlines()[-1] == 'active active'
    main = log(name + '-upgraded-main.log')
    assert 'Recovery HTTPS 200' in main and 'Java Main ' in main and ROOT in main
    guest = os.path.join(ev, 'guest', pkg)
    assert open(os.path.join(guest, 'new.paths')).read() == open(os.path.join(guest, 'cold.paths')).read()
    assert open(os.path.join(guest, 'new.hashes')).read() == open(os.path.join(guest, 'cold.hashes')).read()
    assert open(os.path.join(guest, 'seed.retained')).read() == open(os.path.join(guest, 'upgraded.retained')).read()
    assert open(os.path.join(ev, 'guest', 'cold-final.retained')).read() == open(os.path.join(guest, 'seed.retained')).read()

cold = log('cold-final.log')
for version in ['kura-management-ui installed 3.0.0+api2~git20261206171747.e03c807-354',
                'kura-deployment installed 2.0.0+api2~git20261206171743.a893fa5-354',
                'kura-wires installed 3.0.0+api2~git20261206171917.36b6aff-354',
                'kura-position installed 2.0.0+api2~git20261206171735.9a6c0ea-354']:
    assert version in cold, version
assert cold.count('original records unchanged') == 4
assert cold.count('payload identical to the state right after the upgrade') == 4
assert 'registry entries unchanged after all four upgrades and the cold boot' in cold
assert 'launcher deferring lines this boot: 0' in cold and 'Root now %s' % ROOT in cold
assert 'Recovery HTTPS 200' in log('cold-final-main.log')
assert passed.count('cold-final') == 1 and passed.count('cold-final-main') == 1
for step in ['protected-before', 'start', 'start-state', 'start-main', 'staged-digests-recheck-3', 'park-3', 'protected-after-3', 'container-removed-2']:
    assert passed.count(step) == 1, step
recheck = log('staged-digests-recheck-3.log')
assert recheck.count(': OK') == 4 and 'FAILED' not in recheck
assert log('diff-docker.txt').strip() == '' and log('diff-orb.txt').strip() == '' and log('diff-parallels.txt').strip() == ''
assert 'removed container yofc-component-purge-interrupt-r353-20261207' in log('container-removed-2.log')
assert log('before-docker') == log('after-removal-docker')
assert 'org.eclipse.kura.script.wire' in log('build-kura-wires-offline.retained-first-failed.log')

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R354: on the release set, GWT, Deployment, Wires and Position were each upgraded in place to a same-commit '
      'successor and kept their payload and original records through a cold boot; 6/12')
