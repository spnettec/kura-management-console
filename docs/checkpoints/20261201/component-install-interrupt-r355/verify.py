#!/usr/bin/env python3
"""R355: on the release set, GWT, Deployment, Wires and Position each survived an interrupted install
(half-configured), a same-Root cold boot and dpkg --configure; and the unpacked state across a cold boot,
followed by configure and an in-place downgrade. Read-only: reads the recorded logs and the guest copies."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:13973831'
# label prefix for round A (install interruption) and round B (unpacked), guest work directory, sibling name
# package: (round A label prefix, round B label prefix, guest work directory of round A, of round B, sibling name)
ROUNDS = {'kura-management-ui': ('management-ui', 'management-ui', 'kura-management-ui', 'kura-management-ui', 'management-ui'),
          'kura-deployment': ('deployment-r3', 'deployment', 'kura-deployment-r3', 'kura-deployment', 'deployment'),
          'kura-wires': ('wires-r2', 'wires-r2', 'kura-wires-r2', 'kura-wires-r2', 'wires'),
          'kura-position': ('position', 'position', 'kura-position', 'kura-position', 'position')}
GATED_STATE = ('ActiveState=inactive SubState=dead MainPID=0 ControlPID=0 NRestarts=0 AssertResult=no '
               'UnitFileState=enabled')
A_STEPS = ['install-purge-clean', 'install-interrupt', 'install-verify', 'install-cold-check', 'install-cold-main',
           'install-resume', 'install-resumed-main']
B_STEPS = ['u-purge-clean', 'u-unpack', 'u-unpacked-main', 'u-cold-check', 'u-cold-main', 'u-configure',
           'u-configured-main', 'u-downgrade', 'u-downgraded-main']


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


codes = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line.strip()]
not_ok = {(label, rc) for label, rc in codes if rc != '0'}
assert not_ok == {('deployment-install-verify', '1'), ('deployment-install-verify-2', '1'),
                  ('deployment-r2-install-interrupt', '1'), ('operator-recovery-main', '1')} | {
    (label, '1') for label in ['wires-install-purge-clean', 'position-install-purge-clean']}, not_ok
passed = [label for label, rc in codes if rc == '0']
assert passed.count('position-install-purge-clean') == 1 and passed.count('wires-install-purge-clean') == 1


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


for pkg, (a, b, work_a, work_b, name) in ROUNDS.items():
    for step in A_STEPS:
        assert passed.count('%s-%s' % (a, step)) == 1, (pkg, a, step)
    for step in B_STEPS:
        assert passed.count('%s-%s' % (b, step)) == 1, (pkg, b, step)
    gated = name == 'deployment'
    # GWT's round was recorded with the first wording of the script; the others with the later one.
    old = pkg == 'kura-management-ui'
    if gated:
        runtime = ['kura.service with Deployment not configured (in this boot): ' + GATED_STATE, 'AssertPathExists=!/']
        runtime_round_b = ['kura.service with Deployment not configured (in this boot): ' + GATED_STATE]
        runtime_cold = ['kura.service with Deployment not configured (after']
    elif old:
        runtime = ['launcher deferred management-ui with the package not configured']
        runtime_round_b = ['launcher deferred management-ui (']
        runtime_cold = ['launcher still deferring management-ui after the cold boot']
    else:
        runtime = runtime_round_b = ['launcher deferring %s (in this boot' % name]
        runtime_cold = ['launcher deferring %s (after' % name]
    main_gated = 'Main gate assertion present'
    content(a + '-install-purge-clean', ['clean-purge=0', 'retained successor is newer'])
    content(a + '-install-interrupt', ['dpkg-i-with-registry-lock-held=1 status=install ok half-configured',
                                       'interruption=install ok half-configured',
                                       'payload on disk identical to the configured package',
                                       'registry entry absent; audit rows 4', 'original records unchanged'])
    content(a + '-install-verify', ['payload on disk identical to the configured package; registry entry absent',
                                    'Audit-rows=4', 'Agent APPLIED READY'] + runtime)
    content(a + '-install-cold-check', ['payload unchanged across the cold boot', 'Agent APPLIED READY'] + runtime_cold)
    content(a + '-install-cold-main', ['Recovery HTTPS 200', main_gated if gated else 'Java Main '])
    content(a + '-install-resume', ['same-root-dpkg-configure=0', 'payload identical after configure',
                                   'registry entries as before the round', 'original records unchanged'])
    content(a + '-install-resumed-main', ['Recovery HTTPS 200', 'Java Main ', ROOT])
    if gated:
        content(a + '-install-resume', ['Main gate assertion is gone after configure'])
    content(b + '-u-purge-clean', ['clean-purge=0', 'purged-clean'])
    guest = os.path.join(ev, 'guest', work_b)
    if pkg == 'kura-management-ui':
        # Only unpacked: the four skin files are transferred to the canonical path by Core's addon code policy
        # while postinst runs, so they are not there yet. Everything else is identical.
        text = content(b + '-u-unpack', ['install ok unpacked', 'differ: char', 'registry entry absent; audit rows 4',
                                        'original records unchanged'] + runtime_round_b)
        assert 'payload on disk identical to the configured package' not in text
        seed = open(os.path.join(guest, 'u-seed.payload')).read().splitlines()
        unpacked = open(os.path.join(guest, 'u-unpacked.payload')).read().splitlines()
        missing = [line for line in seed if line not in unpacked]
        assert len(missing) == 4 and all('/opt/eclipse/kura/console/skin/favicon' in line for line in missing), missing
        assert unpacked == [line for line in seed if line not in missing] and len(unpacked) == 6
        assert open(os.path.join(guest, 'u-unpacked.payload')).read() == open(os.path.join(guest, 'u-cold.payload')).read()
        content(b + '-u-cold-check', ['install ok unpacked', 'differ: char', 'Agent APPLIED READY'] + runtime_cold)
    else:
        content(b + '-u-unpack', ['install ok unpacked', 'payload on disk identical to the configured package',
                                  'registry entry absent; audit rows 4', 'original records unchanged'] + runtime_round_b)
        content(b + '-u-cold-check', ['install ok unpacked', 'payload unchanged across the cold boot', 'Agent APPLIED READY']
                + runtime_cold + ([GATED_STATE] if gated else []))
    content(b + '-u-unpacked-main', ['Recovery HTTPS 200', main_gated if gated else 'Java Main '])
    if gated:
        content(a + '-install-cold-check', [GATED_STATE])
    content(b + '-u-cold-main', ['Recovery HTTPS 200', main_gated if gated else 'Java Main '])
    content(b + '-u-configure', ['dpkg-configure=0', 'payload identical after configure',
                                 'registry entries as before the round'])
    content(b + '-u-configured-main', ['Recovery HTTPS 200', 'Java Main ', ROOT])
    content(b + '-u-downgrade', ['downgrade-dpkg=0', 'warning: downgrading %s (' % pkg,
                                 'payload identical to the original package after downgrade',
                                 'original records unchanged'])
    content(b + '-u-downgraded-main', ['Recovery HTTPS 200', 'Java Main ', ROOT])
    # the D-Bus id must differ across each recorded cold boot, taken from the copies made in the guest
    for phase, work in (('i', work_a), ('u', work_b)):
        before = open(os.path.join(ev, 'guest', work, 'dbus.before-' + phase)).read()
        after = open(os.path.join(ev, 'guest', work, 'dbus.cold-' + phase)).read()
        assert before != after and 'data":["' in before and 'data":["' in after, (pkg, phase)
    guest = os.path.join(ev, 'guest', work_b)
    # the explicit assertion is in the logs of every round recorded with the corrected script
    if pkg != 'kura-management-ui':
        content(a + '-install-cold-check', ['D-Bus id changed across the cold boot'])
    if pkg in ('kura-wires', 'kura-position'):
        content(b + '-u-cold-check', ['D-Bus id changed across the cold boot'])

final = log('final-state.log')
for version in ['kura-deployment installed 2.0.0+api2~git20261203142658.a893fa5-1',
                'kura-management-ui installed 3.0.0+api2~git20261203075433.e03c807-1',
                'kura-wires installed 3.0.0+api2~git20261202191014.36b6aff-1',
                'kura-position installed 2.0.0+api2~git20261203211353.9a6c0ea-1',
                'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1']:
    assert version in final, version
assert 'audit-end' in final and 'snapshots-unchanged-since-install' in final and 'Root %s' % ROOT in final
assert 'Recovery HTTPS 200' in log('final-main.log') and 'Java Main ' in log('final-main.log')
content('operator-recovery', ['audit-clean', 'kura-deployment installed', 'kura-wires installed'])
assert 'Recovery HTTPS 200' in log('operator-recovery-main-2.log')
for needle in ['flock-waits 1', 'kura_wires_install.sh', 'kura_deployment_install.sh', 'kura_management_ui_install.sh']:
    assert needle in log('addon-install-scripts.log'), needle
assert 'org.eclipse.kura.script.wire' not in log('addon-install-scripts.log')
for step in ['protected-before', 'protected-after', 'park', 'container-removed', 'identity-anchor', 'successor-staged',
             'installed-main', 'final-state', 'final-main']:
    assert passed.count(step) == 1, step
assert 'removed container yofc-component-install-interrupt-r355-20261207' in log('container-removed.log')
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R355: on the release set, GWT, Deployment, Wires and Position each passed the interrupted install, the '
      'same-Root cold boot, the resumed configure, the unpacked state across a cold boot and the in-place '
      'downgrade; Main is gated while Deployment is not configured; 6/12')
