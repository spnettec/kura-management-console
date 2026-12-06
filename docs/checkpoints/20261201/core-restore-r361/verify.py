#!/usr/bin/env python3
"""R361: on the release set, Core went remove -> cold boot -> reinstall WITHOUT the purge. The user data seeded
before the removal (administrator password, a factory instance, a runtime-data marker, six snapshots) came back
byte for byte before Kura's first start, the installer reported a restored reinstall, the encryption key and the
HTTPS certificate did not change, and the Agent returned to READY without re-authorization.
The diagnostic at the end shows why the seed's _update call did not apply. Read-only."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:14040438'
KEY = '14c98573ebd0fefa6c07bc9966afad1f16bc39fe0b44996c2f12663dd6c68669'
OP = '15e591c4-1815-4ae6-9994-d6f04f18ef36'
SNAPSHOTS = ('snapshot_0.xml,snapshot_1796595996807.xml,snapshot_1796595997195.xml,'
             'snapshot_1796595997284.xml,snapshot_1796596114589.xml,snapshot_1796596158306.xml')
SEEDED = ['user/snapshots/snapshot_0.xml', 'user/snapshots/snapshot_1796595996807.xml',
          'user/snapshots/snapshot_1796595997195.xml', 'user/snapshots/snapshot_1796595997284.xml',
          'user/snapshots/snapshot_1796596114589.xml', 'user/snapshots/snapshot_1796596158306.xml',
          'data/r361-marker.txt']


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len({label for label, rc in rows}) == len(rows)
assert {label for label, rc in rows if rc != '0'} == {'seeded'}
assert len(rows) == 36 and len([label for label, rc in rows if rc == '0']) == 35, len(rows)

content('baseline', ['kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'snapshots: snapshot_0.xml',
                     'retained: absent', 'fence: absent', "Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}",
                     'login as admin with the fixture password: HTTP 200; {"passwordChangeNeeded":true}',
                     'first-login password change: HTTP 204'])
content('seed', ['create\t200', 'update\t200', 'runtime-data marker written: kurad:kurad 644 74 bytes'])
seeded = content('seeded-2', ['H2 provider bundle state: STARTING', 'comes back without a definition',
                              'ignored as OCD for pid r361-mem cannot be found', 'snapshots: ' + SNAPSHOTS,
                              'seeded file: 2ff534271b740065edaf2d899b699800f995240782e192f55ed046e2a897bc04  data/r361-marker.txt'])
assert seeded.count('seeded file: ') == 7
content('remove-dependencies', ['dpkg-remove-dependencies=0', 'registry after the dependency removal: ',
                                'kura-networking config-files', 'kura-wires config-files'])
content('seeded-final', ['MainPID=0 Result=success ExecMainStatus=143 ActiveState=inactive',
                         'the seeded files did not change while the four packages were removed',
                         'the encryption key is byte-identical to the baseline',
                         "Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}"])
removed = content('remove-core', ['dpkg-remove-core=0', 'kura-core config-files',
                                  'retained: present; entries: addon-data,console,data,encryption,framework,log,packages,removal-home.json,systemd,user',
                                  'retained trees: 376K; snapshots in retained: ' + SNAPSHOTS,
                                  "'operation': '" + OP + "'", "'state': 'MAINTENANCE', 'firstAction': 'remove'",
                                  'kura.service: unit-file= load=not-found', 'the encryption key is byte-identical to the baseline',
                                  "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}"])
assert removed.count('seeded file under /var/lib/kura-retained: ') == 7 and ': OK' in removed
assert removed.count(': OK') == 7 and 'FAILED' not in removed
cold = content('cold-removed', ['D-Bus id changed across the cold boot', 'Root ' + ROOT, 'kura-core config-files',
                                'retained: present', 'snapshots in retained: ' + SNAPSHOTS,
                                "'state': 'MAINTENANCE', 'firstAction': 'remove'", "currentReadiness': 'REFUSED'"])
assert cold.count('seeded file under /var/lib/kura-retained: ') == 7 and cold.count(': OK') == 7 and 'FAILED' not in cold
reinstalled = content('reinstall-core', ['apt-install-core=0', 'installer: previous user data was restored',
                                         'Finished. KURA has been reinstalled at /opt/eclipse/kura; previous user data was restored.',
                                         'the retained directory was retired by the reinstall',
                                         'Kura right after the reinstall, before any start command: inactive',
                                         'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'fence: absent',
                                         'kura.service: unit-file=enabled', 'the encryption key is byte-identical to the baseline',
                                         'restored marker: kurad:kurad 644 74 bytes'])
assert reinstalled.count('seeded file under /opt/eclipse/kura: ') == 7 and reinstalled.count(': OK') == 7 and 'FAILED' not in reinstalled
assert reinstalled.count(' kurad:kurad 600') == 6
kura_log = log('guest', 'var', 'log', 'kura_core_install_20261206223837.log')
for needle in ('INSTALLER reinstall', 'Restoring preserved user/, data/, packages/ and siblings/ from the previous installation',
               'Upgrade complete: previous snapshots, deployment packages and keys restored.', 'READY reinstall'):
    assert needle in kura_log, needle
for phase in ('main-after-core-reinstall', 'main-after-siblings', 'main-after-cold', 'main-after-diag', 'installed-main'):
    content(phase, ['Recovery HTTPS 200', 'Java Main ', ROOT])
for phase in ('restored', 'readback', 'readback-cold'):
    text = content(phase, ['login as admin with the fixture password: HTTP 200; {"passwordChangeNeeded":false}',
                           'login admin/admin (the factory default) now: HTTP 401',
                           'the HTTPS certificate is the one the first installation issued',
                           "r361-mem read back from the restored configuration",
                           "'db.connector.url': 'jdbc:h2:mem:r361'",
                           'runtime-data marker: kurad:kurad 644 74 bytes',
                           'r361 runtime-data marker d7dd1063f3f1826a69e1c64140f373e073710f9750240eb6', 'H2 provider bundle state: STARTING'])
    assert text.count('seeded file under /opt/eclipse/kura: ') == 7 and text.count(': OK') == 7 and 'FAILED' not in text
for phase in ('agent-after-core-reinstall', 'agent-after', 'agent-after-cold'):
    content(phase, ["Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}", 'enrollment sockets: active active',
                    'key service: active active'])
content('reinstall-siblings', ['apt-install-siblings=0', 'Main for the sibling reinstall: MainPID=0 ControlPID=0 ActiveState=inactive',
                               'registry: networking,management-ui,wires,deployment',
                               'Kura Deployment addon installation completed.',
                               'CONFIGURED reinstall /opt/eclipse/kura_6.0.0-SNAPSHOT_linux'])
final = content('final-state', ['kura-core installed', 'kura-deployment installed', 'kura-management-ui installed',
                                'kura-networking installed', 'kura-wires installed', 'kura-management-agent installed', 'audit-end',
                                'Registry=networking,management-ui,wires,deployment', 'Root ' + ROOT,
                                KEY + '  /etc/kura/credentials/kura_encryption_key'])
assert final.count(' installed ') == 6 and SNAPSHOTS.replace(',', '\n') in final
before = content('diag-before', ['H2 provider bundle state: STARTING', 'factory pids tracked: 24', 'update\t200',
                                 "'db.connector.url': 'jdbc:h2:mem:r361'", 'definition returned: False',
                                 'snapshot_1796596789797.xml', 'ignored as OCD for pid r361-mem cannot be found'])
assert 'org.eclipse.kura.core.db.H2DbService' not in before.split('factory pids tracked')[1].split('\n')[0]
content('diag-fixture', ['probe bundle installed as a fixture sibling'])
content('diag-request', ['provider bundle: org.eclipse.kura.db.h2db.provider; operation: activate'])
after = content('diag-after', ['H2 provider bundle state: ACTIVE', 'probe bundle: ACTIVE',
                               'both H2 metatype definitions were registered once the provider bundle became ACTIVE',
                               'factory pids tracked: 26', 'update\t200',
                               "'db.connector.url': 'jdbc:h2:mem:r361-changed'", "'db.user': 'SA'",
                               'snapshot_1796596813737.xml', 'Updating Configuration of ConfigurableComponent r361-mem ... Done.'])
assert 'org.eclipse.kura.core.db.H2DbServer,org.eclipse.kura.core.db.H2DbService' in after
for phase in ('baseline', 'seeded-final', 'remove-core', 'cold-removed', 'agent-after', 'agent-after-cold'):
    status = json.load(log('guest', 'agent-status-%s.json' % phase) and open(os.path.join(ev, 'guest', 'agent-status-%s.json' % phase)))
    assert status['state'] == 'APPLIED'
    assert status['currentReadiness'] == ('REFUSED' if phase in ('remove-core', 'cold-removed') else 'READY'), (phase, status)
dbus = {n: log('guest', n) for n in ('dbus.baseline', 'dbus.cold-removed')}
assert len(set(dbus.values())) == 2
assert log('guest', 'seed-hashes') == log('guest', 'seed-hashes.while-running')
assert len(log('guest', 'seed-hashes').strip().splitlines()) == 7
for name in ('https-baseline.sha', 'https-seed.sha', 'https-restored.sha', 'https-readback.sha', 'https-readback-cold.sha'):
    assert log('guest', name) == log('guest', 'https-baseline.sha')
assert log('guest', 'h2-state-before.txt').strip() == 'STARTING' and log('guest', 'h2-state-after.txt').strip() == 'ACTIVE'
assert len(json.load(open(os.path.join(ev, 'guest', 'factories-before.json')))['pids']) == 24
assert len(json.load(open(os.path.join(ev, 'guest', 'factories-after.json')))['pids']) == 26
content('copy-out', ['guest files copied: 89', 'correction: the session files of the REST calls'])
content('container-removed', ['removed container yofc-core-restore-r361-20261207', 'orbstack VMs identical',
                              'parallels VMs identical', 'docker container list identical to before the round'])
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R361: on the release set, Core passed remove -> cold boot -> reinstall without purge: the seeded user data '
      'was restored byte for byte, the administrator password, the configuration, the HTTPS certificate and the '
      'encryption key survived, and the Agent returned to READY; the diagnostic shows the H2 definitions are '
      'registered only once the lazy provider bundle is active; 6/12')
