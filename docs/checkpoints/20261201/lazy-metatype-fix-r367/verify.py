#!/usr/bin/env python3
"""R367: the fix for definitions of bundles waiting in lazy STARTING (kura 9896e3e8).
Unit: a real-framework regression test fails without the change and the module's 313 tests pass with it.
Build: the Core deb was built from the commit with the release procedure.
Package: on the release set the Core was upgraded in place; the H2 provider still waits in STARTING, both H2
definitions are registered, an update of the default H2 instance applies and merges defaults, and every other
definition, bundle state and tracked instance is unchanged. Read-only."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
COMMIT = '9896e3e83651d90be0f49f6e1fed70bcd9405c7c'
DEB = 'a2d7e11b31e03e2c9ddc89b431cf90b6374f40af5dcdc087ea0b3f92274b9d8a'
TRACKER = 'a0ffbb8fdf29486275b53cdd52bb03ffca94a45beaf9c495da7e4bf6147ad091'
VERSION = '6.0.0+api2~git20261207011201.9896e3e-1'


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8', errors='replace').read()


def content(label, needles):
    text = log(*label.split('/'))
    for needle in needles:
        assert needle in text, (label, needle)
    return text


# the commit and the patch
commit = open(os.path.join(here, 'patch', 'fix-9896e3e.commit.txt'), encoding='utf-8').read()
assert commit.startswith(COMMIT) and 'Register component definitions of bundles that wait in lazy STARTING' in commit
patch = open(os.path.join(here, 'patch', 'fix-9896e3e.patch'), encoding='utf-8').read()
for needle in ('a/kura/org.eclipse.kura.core.configuration/src/main/java/org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker.java',
               'b/kura/org.eclipse.kura.core.configuration/src/test/java/org/eclipse/kura/core/configuration/LazyBundleMetadataTest.java',
               'SynchronousBundleListener', 'BundleEvent.LAZY_ACTIVATION', 'registerDefinitionsOfAWaitingLazyBundle', 'Bundle.STARTING',
               'super(context, Bundle.ACTIVE, null)', 'this.waitingLazy.remove(bundle)', 'BundleEvent.UNINSTALLED'):
    assert needle in patch, needle
assert 'immediate' not in patch.split('LazyBundleMetadataTest.java')[0].split('@@')[1]   # no component declaration is touched

# unit tests
rows = [line.split('\t') for line in log('tests', 'attempts', 'exit-codes.tsv').splitlines() if line]
assert {label: rc for label, rc in rows if label.startswith(('build-', 'core-'))} == {'build-support': '0', 'core-reactor': '0', 'core-deb': '0'}
rows = [row for row in rows if not row[0].startswith(('build-', 'core-'))]
assert {label for label, rc in rows if rc == '0'} == {'module-tests-with-fix-8', 'module-tests-with-fix-again-8', 'module-tests-with-fix-10', 'module-tests-with-fix-again-10'}
assert {label for label, rc in rows if rc != '0'} == {'module-tests-with-fix', 'module-tests-with-fix-2', 'module-tests-with-fix-3', 'module-tests-with-fix-4', 'module-tests-with-fix-5', 'module-tests-with-fix-6', 'module-tests-with-fix-7', 'module-tests-with-fix-9', 'module-tests-without-fix-8', 'module-tests-without-fix-10'}
withfix = content('tests/module-tests-with-fix.log', ['Tests run: 313, Failures: 0, Errors: 0, Skipped: 0', 'BUILD SUCCESS',
                                                     'LazyBundleMetadataTest', 'Tests run: 2, Failures: 0, Errors: 0, Skipped: 0'])
without = content('tests/module-tests-without-fix.log', ['BUILD FAILURE',
                 'LazyBundleMetadataTest.waitingLazyBundlesAreRegisteredOnceNotRepeatedWhenActiveAndWithdrawnOnRemoval:96 expected: <1> but was: <null>',
                 'NoSuchMethod org.eclipse.kura.core.configuration.ComponentMetaTypeBundleTracker.waitingLazyListener()'])
assert 'Tests run: 2, Failures: 1, Errors: 1, Skipped: 0' in without
content('tests/module-tests-with-fix-again.log', ['BUILD SUCCESS', 'Tests run: 2, Failures: 0, Errors: 0, Skipped: 0'])

# the build
assert log('build', 'core-revision').strip() == COMMIT
assert log('build', 'core-sha256.txt').split()[0] == DEB and VERSION in log('build', 'core-sha256.txt')
assert log('build', 'tracker-class.sha256').strip() == TRACKER
for step in ('build-support', 'core-reactor', 'core-deb'):
    content('build/%s.log' % step, ['BUILD SUCCESS'])
assert log('build', 'core-reactor.log').count('SUCCESS [') >= 58 and 'FAILURE [' not in log('build', 'core-reactor.log')
deb = '/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/lazy-metatype-r367/artifacts/kura_%s_arm64.deb' % VERSION
assert os.path.exists(deb)

# the package on the release set
rows = [line.split('\t') for line in log('verify', 'exit-codes.tsv').splitlines() if line]
assert len(rows) == 19 and {label for label, rc in rows if rc != '0'} == {'diag-after-cold', 'copy-out'}
assert len([label for label, rc in rows if rc == '0']) == 17
upgrade = content('verify/upgrade.log', ['the fixed package is newer than the installed release package: 6.0.0+api2~git20261205025458.a04b2f5-1 -> ' + VERSION,
                  'Unpacking kura-core (' + VERSION + ') over (6.0.0+api2~git20261205025458.a04b2f5-1)', 'Finished. KURA has been UPGRADED in place',
                  'dpkg-install-core-fixed=0', 'fence: absent', 'no upgrade recovery copy left',
                  'tracker class in the installed bundle: ' + TRACKER, 'the installed bundle carries the fixed tracker class',
                  'Upgrade complete: previous snapshots, deployment packages and keys restored.'])
content('verify/versions-after.log', ['kura-core installed ' + VERSION, 'audit-end', 'the encryption key and the snapshots are unchanged by the upgrade'])
before = json.load(open(os.path.join(ev, 'verify', 'guest', 'diag-baseline.json')))
fixed = json.load(open(os.path.join(ev, 'verify', 'guest', 'diag-fixed.json')))
cold = json.load(open(os.path.join(ev, 'verify', 'guest', 'diag-fixed-cold.json')))
kura = lambda doc: [r for r in doc['rows'] if r['bundle'] != 'org.apache.felix.fileinstall']  # noqa: E731
assert len(kura(before)) == 38
assert sorted(r['definition'] for r in kura(before) if r['registered'] == 'NO') == [
    'org.eclipse.kura.core.db.H2DbServer', 'org.eclipse.kura.core.db.H2DbService', 'org.eclipse.kura.deployment.agent', 'org.eclipse.kura.wire.AIComponent']
assert fixed['bundles'] == before['bundles']
for doc in (fixed, cold):
    assert sorted(r['definition'] for r in kura(doc) if r['registered'] == 'NO') == []
    assert [(r['definition'], r['bundle']) for r in kura(doc)] == [(r['definition'], r['bundle']) for r in kura(before)]
    assert len(doc['bundles']) == 244
    # the one state that differs after the cold boot is the Equinox console (no definitions), read before it was attached
    assert {k for k in before['bundles'] if before['bundles'][k] != doc['bundles'][k]} <= {'org.eclipse.equinox.console'}
    assert doc['bundles']['org.eclipse.kura.db.h2db.provider'] == 'STARTING'
    assert sorted(doc['tracked']) == sorted(before['tracked'])
    assert sorted(set(doc['factories']) - set(before['factories'])) == ['org.eclipse.kura.core.db.H2DbServer', 'org.eclipse.kura.core.db.H2DbService']
    assert sorted((p['pid'], p['update_status'], p['applied']) for p in doc['probes']) == [
        ('org.eclipse.kura.cloud.CloudService', 200, False), ('org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport', 200, False),
        ('org.eclipse.kura.data.DataService', 200, False)]
    assert doc['h2'] == {'marker_status': 200, 'marker_applied': True, 'definition': True, 'checkpoint_before': 900, 'checkpoint_set_status': 200,
                         'checkpoint_applied': 1000, 'checkpoint_invalid_status': 200, 'checkpoint_after_invalid': 1, 'checkpoint_restored': 900,
                         'restore_status': 200}
assert before['h2'] == {'marker_status': 200, 'marker_applied': False, 'definition': False}
assert before['bundles']['org.eclipse.kura.db.h2db.provider'] == 'STARTING' and len(before['factories']) == 24
text = log('verify', 'diag-fixed.log')
for needle in ('org.eclipse.kura.core.db.H2DbService                       factory STARTING  org.eclipse.kura.db.h2db.provider  H2DbService(delayed), H2DbServer(immediate)  yes',
               'H2 provider bundle state: STARTING; definition returned: True; marker _update=200 applied=True',
               "'checkpoint_applied': 1000", "'checkpoint_after_invalid': 1", "'checkpoint_restored': 900"):
    assert needle in text, needle
text = log('verify', 'diag-after-cold-2.log')
assert 'H2 provider bundle state: STARTING; definition returned: True; marker _update=200 applied=True' in text
for label in ('installed-main', 'main-after-upgrade', 'main-after-cold'):
    content('verify/%s.log' % label, ['Java Main ', 'Recovery HTTPS 200', 'Root 44:14081942'])
klog = log('verify', 'guest', 'var', 'log', 'kura.log').splitlines()
boots = [i for i, l in enumerate(klog) if 'Starting LinuxUdevNative Thread' in l]
assert len(boots) == 3
segments = [klog[boots[n]:(boots[n + 1] if n + 1 < len(boots) else len(klog))] for n in range(3)]
assert sum(1 for l in segments[0] if 'ignored as OCD' in l) == 2
assert all(not any('ignored as OCD' in l for l in seg) for seg in segments[1:])
def early(seg):
    return {re.search(r'service.pid\): (\S+) is created before OCD', l).group(1) for l in seg if 'created before OCD' in l}
release_second_boot = {'org.eclipse.kura.clock.ClockService', 'org.eclipse.kura.core.token.jwt.issuer.JwtIssuingService', 'org.eclipse.kura.core.token.jwt.verifier.JwtVerificationService',
                       'org.eclipse.kura.deployment.agent', 'org.eclipse.kura.http.server.manager.HttpService', 'org.eclipse.kura.internal.rest.provider.RestService',
                       'org.eclipse.kura.watchdog.WatchdogService', 'org.eclipse.kura.wire.graph.WireGraphService'}   # R366, release Core, second boot
assert early(segments[1]) <= release_second_boot and early(segments[2]) <= release_second_boot
for needle in ('removed container yofc-lazy-metatype-fix-r367-20261207', 'no container of this round is running', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('verify', 'container-removed.log'), needle
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log('verify', n).strip() == '', n
content('verify/copy-out-2.log', ['guest files copied: 20', 'no package or password file was copied'])
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R367: definitions of bundles waiting in lazy STARTING are registered (kura 9896e3e8); the regression test '
      'fails without it and 313 module tests pass with it; the Core built from the commit was upgraded in place on '
      'the release set: H2 stays STARTING and is now registered and editable, everything else unchanged; 6/12')
