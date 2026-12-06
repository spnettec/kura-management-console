#!/usr/bin/env python3
"""R353: on the release set, GWT, Deployment, Wires and Position each survive an interrupted direct purge, a
same-Root cold boot, the resumed purge, a cold boot with the package absent, and a reinstall of the retained deb.
Read-only: reads the recorded logs and the lists copied out of the guest. No runtime claim beyond them."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:13966159'
PACKAGES = {'management-ui': ('kura-management-ui', 10), 'deployment': ('kura-deployment', 12),
            'wires': ('kura-wires', 17), 'position': ('kura-position', 8)}
PHASES = ['baseline', 'interrupt', 'verify-interrupted', 'cold-check', 'resume', 'absent-prepare', 'absent-cold',
          'reinstall', 'reinstalled-prepare', 'reinstalled-cold']


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


codes = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line.strip()]
failed = {(label, rc) for label, rc in codes if rc != '0'}
assert failed == {('base-versions-2', '127'), ('installed-payload-versions', '127'), ('management-ui-baseline', '1')}, failed
passed = [label for label, rc in codes if rc == '0']

for name, (pkg, entries) in PACKAGES.items():
    for step in PHASES + ['resumed-main', 'absent-cold-main', 'final-main']:
        assert passed.count('%s-%s' % (name, step)) == 1, (name, step)
    interrupt = log(name + '-interrupt.log')
    assert 'interruption=postrm-registry-lock-timeout' in interrupt
    assert 'installed-direct-purge-held-lock=1 status=purge ok half-installed' in interrupt
    assert 'Removing %s (' % pkg in interrupt and 'registry removal failed.' in interrupt
    assert 'status=purge ok half-installed' in log(name + '-verify-interrupted.log')
    assert 'Audit-rows=4' in log(name + '-verify-interrupted.log') and 'Audit-rows=4' in log(name + '-cold-check.log')
    assert 'before the cold boot %s)' % ROOT in log(name + '-cold-check.log')
    resume = log(name + '-resume.log')
    assert 'same-root-dpkg-purge-resume=0' in resume and 'unknown ok not-installed' in resume and 'Audit-rows=0' in resume
    absent = log(name + '-absent-cold.log')
    assert 'unknown ok not-installed' in absent and 'Audit-rows=0' in absent and 'Root now %s' % ROOT in absent
    reinstall = log(name + '-reinstall.log')
    assert 'same-root-original-dpkg-install=0' in reinstall
    assert 'payload identical after reinstall (%d entries)' % entries in reinstall
    assert 'install ok installed' in reinstall
    cold = log(name + '-reinstalled-cold.log')
    assert 'payload identical after the cold boot (%d entries)' % entries in cold and 'Audit-rows=0' in cold
    unchanged = sum(log(name + '-' + step + '.log').count('7 original records unchanged') for step in PHASES)
    assert unchanged == 9, (name, unchanged)
    for step in ['resumed-main', 'absent-cold-main', 'final-main']:
        main = log(name + '-' + step + '.log')
        assert 'Recovery HTTPS 200' in main and 'MainPID=' in main and 'Java Main ' in main and ROOT in main, (name, step)
    seed = log('guest', pkg, 'seed.payload')
    assert len(seed.splitlines()) == entries, (name, len(seed.splitlines()))
    assert seed == log('guest', pkg, 'reinstalled.payload') == log('guest', pkg, 'reinstalled-cold.payload')

assert log('final-payload-set.log').count('final payload identical to the pre-purge payload') == 4
versions = log('base-versions-3.log')
for line in ['kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1',
             'kura-networking installed 3.0.0~git20261205102111.729c661-297',
             'kura-management-agent installed 0.1.0~r289.017f799-1',
             'kura-management-ui installed 3.0.0+api2~git20261203075433.e03c807-1',
             'kura-deployment installed 2.0.0+api2~git20261203142658.a893fa5-1',
             'kura-wires installed 3.0.0+api2~git20261202191014.36b6aff-1',
             'kura-position installed 2.0.0+api2~git20261203211353.9a6c0ea-1']:
    assert line in versions, line
final = log('final-state.log')
assert 'Registry=networking,management-ui,deployment,wires,position' in final and 'audit-end' in final
assert final.count(' installed ') == 7 and 'Root %s' % ROOT in final
assert log('guest', 'root').strip() == ROOT
assert log('registry-installed.log').count('Registry=networking,management-ui,deployment,wires,position') == 1
assert log('maintainer-scripts.log').count('lock-mentions 3') == 4
assert log('diff-docker-sorted.txt').strip() == '' and log('diff-orb.txt').strip() == '' and log('diff-parallels.txt').strip() == ''
assert sum(open(os.path.join(ev, n), encoding='utf-8').read().count('Agent APPLIED READY') for n in os.listdir(ev) if n.endswith('.log')) == 20

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R353: on the release set, GWT, Deployment, Wires and Position each passed the interrupted direct purge, the '
      'same-Root cold boot, the resumed purge, the cold boot with the package absent and the reinstall; 6/12')
