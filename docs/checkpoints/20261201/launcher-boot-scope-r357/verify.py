#!/usr/bin/env python3
"""R357: after a real cold boot with a package left unpacked, the CURRENT Main invocation's own journal contains the
launcher line deferring that package (ten packages), or Main is gated off (Deployment). Read-only."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
SCENES = {'evidence': ['management-ui', 'wires', 'position', 'artemis', 'deployment'],
          'evidence-six': ['triton', 'yofc-runtime', 'camel', 'opcua', 'cloud', 'container']}
GATED = ('ActiveState=inactive SubState=dead MainPID=0 ControlPID=0 NRestarts=0 AssertResult=no '
         'UnitFileState=enabled')


def log(scene, *parts):
    return open(os.path.join(here, scene, *parts), encoding='utf-8').read()


def content(scene, label, needles):
    text = log(scene, label + '.log')
    for needle in needles:
        assert needle in text, (scene, label, needle)
    return text


total = 0
for scene, names in SCENES.items():
    rows = [line.split('\t') for line in log(scene, 'exit-codes.tsv').splitlines() if line]
    assert rows and all(rc == '0' for _, rc in rows), scene
    passed = [label for label, _ in rows]
    for step in ['protected-before', 'protected-after', 'create', 'stage', 'install', 'setup', 'installed-main',
                 'final-state', 'park']:
        assert passed.count(step) == 1, (scene, step)
    for name in names:
        total += 1
        for step in ['unpack', 'cold', 'cold-main', 'configure', 'configured-main']:
            assert passed.count('scope-%s-%s' % (name, step)) == 1, (scene, name, step)
        content(scene, 'scope-%s-unpack' % name, ['clean-purge=0', 'dpkg-unpack=0',
                                                   'unpacked in this boot; registry entry absent'])
        cold = content(scene, 'scope-%s-cold' % name, ['D-Bus id changed across the cold boot', 'Agent APPLIED READY'])
        if name != 'deployment':
            line = "Debian sibling '%s' is not configured; deferring its bundles" % name
            assert cold.count(line) == 1, (scene, name)
            assert 'current Main invocation ' in cold and 'launcher lines naming %s in this invocation: 1; ' % name in cold
            assert 'all deferring lines in this invocation: 1' in cold
            content(scene, 'scope-%s-cold-main' % name, ['Recovery HTTPS 200', 'Java Main '])
        else:
            assert 'deferring its bundles' not in cold
            content(scene, 'scope-deployment-cold', ['AssertPathExists=!/', 'Assertion failed on job for kura.service.',
                                                     GATED])
            content(scene, 'scope-deployment-cold-main', ['Main gate assertion present', 'Recovery HTTPS 200'])
        content(scene, 'scope-%s-configure' % name, ['dpkg-configure=0', 'Agent APPLIED READY'])
        main = content(scene, 'scope-%s-configured-main' % name, ['Recovery HTTPS 200', 'Java Main '])
    final = log(scene, 'final-state.log')
    assert 'audit-end' in final and final.count(' installed ') >= 8 and 'Registry=' in final
    for n in ('diff-docker-sorted.txt', 'diff-orb.txt', 'diff-parallels.txt'):
        assert log(scene, n).strip() == '', (scene, n)
    assert 'removed container' in log(scene, 'container-removed.log')
assert total == 11

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R357: after a real cold boot with the package unpacked, the current Main invocation logs that it defers the '
      'package for ten packages, and Main is gated for Deployment; 6/12')
