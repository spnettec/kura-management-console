#!/usr/bin/env python3
"""R362: on the release set, the Core package was unpacked over the installed one (an in-place upgrade stopped
after the unpack), cold-booted in the unpacked state and then configured. The fence kept Kura from starting at
the cold boot, nothing was configured behind the operator's back, the Agent stayed APPLIED/REFUSED with its
service running, and dpkg --configure restored the seeded user data byte for byte before Kura's first start.
Read-only."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:14046305'
KEY = '553d54ad70e0a9eeb169b326eb84d8c4f4375e8116a7d26e70b48c1f825ce3d7'
VER = '6.0.0+api2~git20261205025458.a04b2f5-1'
FENCE = "'state': 'MAINTENANCE', 'firstAction': 'upgrade'"
COPY = '.capture.json,.old-home,.payload-issued.json,addon-data,bin,console,data,encryption,framework,libexec,log,packages,siblings,systemd,user'
SNAPSHOTS = 'snapshot_0.xml,snapshot_1796597298518.xml,snapshot_1796597299224.xml'


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len({label for label, rc in rows}) == len(rows)
assert {label for label, rc in rows if rc != '0'} == {'unpack-core', 'unpacked-state', 'copy-out', 'copy-out-2'}
assert len(rows) == 26 and len([label for label, rc in rows if rc == '0']) == 22

content('baseline', ['kura-core installed ' + VER, 'snapshots: snapshot_0.xml', 'retained: absent', 'fence: absent',
                     "Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}",
                     'login as admin with the fixture password: HTTP 200; {"passwordChangeNeeded":true}',
                     'first-login password change: HTTP 204'])
content('seed', ['create\t200', 'runtime-data marker written: kurad:kurad 644 74 bytes'])
seeded = content('seeded', ['r362-mem is registered with the value submitted at creation', 'snapshots: ' + SNAPSHOTS,
                            'seeded file: bdbdbfcd1e486169510f8d6e23fc07c01a544795fab52303ec08af85cff7f8b6  data/r362-marker.txt'])
assert seeded.count('seeded file: ') == 4
content('unpack-core', ['dpkg-unpack-core=0', 'Unpacking kura-core (' + VER + ') over (' + VER + ')',
                        'Upgrading KURA: stopping the running instance; snapshots, deployment packages and keys are preserved.',
                        'package state: iU  unpacked ' + VER,
                        'The following packages have been unpacked but not yet configured.',
                        "'state': 'MAINTENANCE', 'firstAction': 'upgrade'", 'upgrade recovery copy: ' + COPY,
                        'kura.service: unit-file=enabled load=loaded active=inactive mainpid=0',
                        'unit assertion lines: AssertPathExists=!/var/lib/kura-key-service/maintenance.json;'
                        'AssertPathExists=/etc/kura/credentials/kura_encryption_key'])
state = content('unpacked-state-2', ['install tree snapshots (factory): snapshot_0.xml',
                                     'the encryption key is byte-identical to the baseline',
                                     "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}",
                                     'Agent service: NRestarts=0 ActiveState=active SubState=running',
                                     'registry in the upgrade copy: networking,management-ui,deployment,wires',
                                     'kura-networking installed', 'kura-wires installed', 'kura-deployment installed',
                                     'kura-management-ui installed', 'kura-core unpacked ' + VER])
assert state.count('seeded file under /opt/eclipse/.kura-preserve: ') == 4 and state.count('seeded file under /opt/eclipse/.kura-preserve/.old-home: ') == 4
assert state.count(': OK') == 8 and 'FAILED' not in state and 'No such file' not in state
cold = content('cold-unpacked', ['D-Bus id changed across the cold boot', 'package state: iU  unpacked ' + VER,
                                 'The following packages have been unpacked but not yet configured.',
                                 "'state': 'MAINTENANCE', 'firstAction': 'upgrade'", 'upgrade recovery copy: ' + COPY,
                                 'kura.service: unit-file=enabled load=loaded active=inactive mainpid=0',
                                 'Result=success NRestarts=0 LoadState=loaded ActiveState=inactive SubState=dead AssertResult=no',
                                 'AssertPathExists=!/var/lib/kura-key-service/maintenance.json',
                                 'the encryption key is byte-identical to the baseline',
                                 "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}",
                                 'Agent service: NRestarts=0 ActiveState=active SubState=running',
                                 'registry in the upgrade copy: networking,management-ui,deployment,wires'])
assert cold.count('seeded file under /opt/eclipse/.kura-preserve: ') == 4 and cold.count('seeded file under /opt/eclipse/.kura-preserve/.old-home: ') == 4
assert cold.count(': OK') == 8 and 'FAILED' not in cold
conf = content('configure-core', ['dpkg-configure-core=0', 'CONFIGURED upgrade /opt/eclipse/kura_6.0.0-SNAPSHOT_linux',
                                  'the upgrade recovery copy was retired by the configure',
                                  'the encryption key is byte-identical to the baseline',
                                  'Upgrade complete: previous snapshots, deployment packages and keys restored.',
                                  'Kura right after the configure, before any start command: inactive',
                                  'kura-core installed ' + VER, 'kura.service: unit-file=enabled', 'snapshots: ' + SNAPSHOTS])
assert conf.count('seeded file under /opt/eclipse/kura: ') == 4 and conf.count(': OK') == 4 and 'FAILED' not in conf
assert 'MAINTENANCE' not in conf
kura_logs = [log('guest', 'var', 'log', n) for n in os.listdir(os.path.join(ev, 'guest', 'var', 'log')) if n.startswith('kura_core_install_')]
upgrade_log = [t for t in kura_logs if 'INSTALLER upgrade' in t]
assert upgrade_log and any('Upgrade complete: previous snapshots, deployment packages and keys restored.' in t for t in upgrade_log)
assert all('READY upgrade' in t for t in upgrade_log)
for phase in ('main-after-configure', 'main-after-cold', 'installed-main'):
    content(phase, ['Recovery HTTPS 200', 'Java Main ', ROOT])
for phase in ('readback', 'readback-cold'):
    text = content(phase, ['login as admin with the fixture password: HTTP 200; {"passwordChangeNeeded":false}',
                           'login admin/admin (the factory default) now: HTTP 401',
                           'the HTTPS certificate is the one the first installation issued',
                           "'db.connector.url': 'jdbc:h2:mem:r362'",
                           'runtime-data marker: kurad:kurad 644 74 bytes',
                           'r362 runtime-data marker 7bff8fcfb4ae57014d64436a97798a2247e82030379f0d37',
                           'snapshots: ' + SNAPSHOTS, 'H2 provider bundle state: STARTING'])
    assert text.count('seeded file under /opt/eclipse/kura: ') == 4 and text.count(': OK') == 4 and 'FAILED' not in text
for phase in ('agent-after', 'agent-after-cold'):
    content(phase, ["Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}", 'enrollment sockets: active active',
                    'key service: active active'])
final = content('final-state', ['kura-core installed', 'kura-deployment installed', 'kura-management-ui installed',
                                'kura-networking installed', 'kura-wires installed', 'kura-management-agent installed', 'audit-end',
                                'Registry=networking,management-ui,deployment,wires', 'Root ' + ROOT,
                                KEY + '  /etc/kura/credentials/kura_encryption_key', 'no upgrade recovery copy'])
assert final.count(' installed ') == 6
for phase in ('baseline', 'unpacked-state', 'cold-unpacked', 'agent-after', 'agent-after-cold'):
    status = json.load(open(os.path.join(ev, 'guest', 'agent-status-%s.json' % phase)))
    assert status['state'] == 'APPLIED'
    assert status['currentReadiness'] == ('REFUSED' if phase in ('unpacked-state', 'cold-unpacked') else 'READY'), (phase, status)
dbus = {n: log('guest', n) for n in ('dbus.baseline', 'dbus.cold-unpacked')}
assert len(set(dbus.values())) == 2
assert len(log('guest', 'seed-hashes.while-running').strip().splitlines()) == 4
for name in ('https-seed.sha', 'https-readback.sha', 'https-readback-cold.sha'):
    assert log('guest', name) == log('guest', 'https-baseline.sha')
content('copy-out-3', ['guest files copied: 36', 'no package, password or session-cookie file was copied'])
content('container-removed', ['removed container yofc-core-unpacked-r362-20261207', 'no container of this round is running',
                              'orbstack VMs identical', 'parallels VMs identical'])
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R362: on the release set, Core passed dpkg --unpack over the installed package -> cold boot (fence kept Kura '
      'from starting, package still unpacked, Agent APPLIED/REFUSED) -> dpkg --configure (user data restored byte for '
      'byte before the first start, Agent READY), and again after a second cold boot; 6/12')
