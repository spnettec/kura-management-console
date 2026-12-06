#!/usr/bin/env python3
"""R360: on the release set, Core went remove -> cold boot -> purge -> cold boot -> reinstall following the package's
own scripts. User data was retained on remove and destroyed on purge, the encryption key never changed, the
maintenance fence lived until the reinstall settled it, and the Agent returned to READY without re-authorization.
Read-only."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:14015657'
KEY = 'dbe8ac4225c4d87dcb71c9fc09fde4d6554f0990d01c953ac1b33623ea760200'
OP = 'aa9042f0-eb0d-4b69-96a4-b5bd2b799972'


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert {label for label, rc in rows if rc != '0'} == {'main-after-dependency-removal', 'reinstall-siblings'}
passed = [label for label, rc in rows if rc == '0']
for step in ['protected-before', 'create', 'stage', 'install', 'identity-anchor', 'installed-main', 'baseline',
             'remove-dependencies', 'kura-state-after-dependency-removal', 'start-kura-after-dependency-removal',
             'main-after-dependency-removal-2', 'remove-core', 'cold-removed', 'purge-core', 'cold-purged',
             'reinstall-core', 'main-after-core-reinstall', 'agent-after-core-reinstall',
             'recover-siblings-install', 'main-after-siblings', 'identity-after', 'agent-after', 'final-state',
             'park', 'protected-after']:
    assert passed.count(step) == 1, step

content('baseline', ['Root ' + ROOT, 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'retained: absent',
                     'fence: absent', 'snapshots: snapshot_0.xml'])
content('remove-dependencies', ['dpkg-remove-dependencies=0', 'kura-networking config-files', 'kura-management-ui config-files',
                               'kura-deployment config-files', 'kura-wires config-files', 'kura-core installed'])
content('kura-state-after-dependency-removal',
        ['ExecMainStatus=143 ActiveState=inactive', 'the package scripts stopped Kura (SIGTERM, 143)'])
content('main-after-dependency-removal-2', ['Recovery HTTPS 200', 'Java Main ', ROOT])
removed = content('remove-core', ['dpkg-remove-core=0', 'kura-core config-files', 'kura.service: unit-file= load=not-found',
                                 'retained: present; entries: addon-data,console,data,encryption,framework,log,packages,removal-home.json,systemd,user',
                                 "'operation': '" + OP + "'", 'snapshots in retained: snapshot_0.xml',
                                 "'state': 'MAINTENANCE', 'firstAction': 'remove'", "'currentReadiness': 'REFUSED'"])
assert "'db:Status-Status' kura-core" not in removed
content('cold-removed', ['D-Bus id changed across the cold boot', 'Root ' + ROOT, 'kura-core config-files',
                         'retained: present', 'snapshots in retained: snapshot_0.xml', "'state': 'MAINTENANCE'",
                         'kura_encryption_key: OK', "'currentReadiness': 'REFUSED'"])
purged = content('purge-core', ['dpkg-purge-core=0', 'kura-core not-installed', 'the encryption key is byte-identical to the baseline',
                                 'retained: absent', "'state': 'MAINTENANCE', 'firstAction': 'remove'",
                                 'snapshot files anywhere under /var/lib or /opt: \n', "'currentReadiness': 'REFUSED'"])
assert 'not empty so not removed' in purged
content('cold-purged', ['D-Bus id changed across the second cold boot', 'kura-core not-installed', 'retained: absent',
                        "'state': 'MAINTENANCE'", "'currentReadiness': 'REFUSED'"])
content('reinstall-core', ['apt-install-core=0', 'the encryption key is still byte-identical to the baseline',
                          'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'fence: absent',
                          'kura.service: unit-file=enabled', 'existing encrypted data was not reencrypted'])
content('main-after-core-reinstall', ['Recovery HTTPS 200', 'Java Main ', ROOT])
content('agent-after-core-reinstall', ["'state': 'APPLIED', 'currentReadiness': 'READY'",
                                       'enrollment sockets: active active', 'key service: active active'])
content('reinstall-siblings.first-attempt-main-was-active', ['apt-install-siblings=100',
        'E: Sub-process /usr/bin/dpkg returned an error code (1)'])
assert 'Deployment Main maintenance: the installed Main must be inactive before changing Deployment code' in log('guest', 'reinstall-siblings.log')
content('recover-siblings-install', ['Deployment Main maintenance: the installed Main must be inactive before changing Deployment code',
                                    'dpkg-configure-three=0', 'apt-install-deployment-with-main-inactive=0',
                                    'registry: management-ui,networking,wires,deployment'])
content('main-after-siblings', ['Recovery HTTPS 200', 'Java Main ', ROOT])
content('identity-after', ['login admin/admin after the purge and reinstall: HTTP 200; {"passwordChangeNeeded":true}'])
content('agent-after', ["'state': 'APPLIED', 'currentReadiness': 'READY'"])
final = content('final-state', ['kura-core installed', 'kura-deployment installed', 'kura-management-ui installed',
                               'kura-networking installed', 'kura-wires installed', 'kura-management-agent installed', 'audit-end',
                               'Registry=management-ui,networking,wires,deployment', 'Root ' + ROOT,
                               KEY + '  /etc/kura/credentials/kura_encryption_key',
                               'snapshot_0.xml'])
assert final.count(' installed ') == 6

guest = os.path.join(ev, 'guest')
assert open(os.path.join(guest, 'baseline-hashes')).read().split()[0] == KEY
for phase in ('baseline', 'remove-core', 'cold-removed', 'purge-core', 'cold-purged', 'agent-after'):
    status = json.load(open(os.path.join(guest, 'agent-status-%s.json' % phase)))
    assert status['state'] == 'APPLIED'
    assert status['currentReadiness'] == ('READY' if phase in ('baseline', 'agent-after') else 'REFUSED'), (phase, status)
dbus = {n: open(os.path.join(guest, n)).read() for n in ('dbus.baseline', 'dbus.cold-removed', 'dbus.cold-purged')}
assert len(set(dbus.values())) == 3
for n in ('diff-docker-sorted.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
content('container-removed', ['removed container yofc-core-purge-r360-20261207', 'orbstack VMs identical', 'parallels VMs identical'])

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R360: on the release set, Core passed remove -> cold boot -> purge -> cold boot -> reinstall with the '
      'encryption key unchanged, the Agent back to READY without re-authorization, and the package rules observed; 6/12')
