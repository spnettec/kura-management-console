#!/usr/bin/env python3
"""R365: on the release set a fresh Core installation was SIGKILLed (the whole unit cgroup) as soon as the
installer log showed PREPARED. The package stayed half-configured with the fence up; after a cold boot nothing had
configured it and Kura was kept from starting by the fence assertion; dpkg --configure resumed without rerunning the
installer and reached READY; the installer's remaining steps and a second cold boot gave a legal Main and an
APPLIED/READY Agent. Read-only."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
VER = '6.0.0+api2~git20261205025458.a04b2f5-1'
FENCE = "{'id': 'aad9d7c1-a7b0-44b3-8dcd-d4e04c8e6dff', 'state': 'MAINTENANCE', 'firstAction': 'install'}"


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8', errors='replace').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len(rows) == 18 and {label for label, rc in rows if rc != '0'} == {'install-b', 'install-b-2'}
assert len([label for label, rc in rows if rc == '0']) == 16

killed = content('install-a', ['unit after the kill: MainPID=0 Result=signal ExecMainCode=2 ActiveState=failed SubState=failed',
                               'PREPARED install /opt/eclipse/kura_6.0.0-SNAPSHOT_linux', 'kura-core iF  half-configured ' + VER,
                               'The following packages are only half configured', 'dpkg processes left: 0'])
assert killed.count('PREPARED install') == 2 and 'READY install' not in killed   # the phase list and the last line
state = content('state-killed', ['kura-core iF  half-configured ' + VER, 'kura-management-agent installed',
               'The following packages are only half configured', 'fence: ' + FENCE,
               'kura.service: unit-file=enabled load=loaded active=inactive mainpid=0 nrestarts=0',
               'AssertPathExists=!/var/lib/kura-key-service/maintenance.json;AssertPathExists=/etc/kura/credentials/kura_encryption_key',
               'kura-key-recovery: inactive', 'agent service: MainPID=0 ActiveState=inactive UnitFileState=disabled',
               'agent: not initialized yet', 'encryption key: 7ab7fd347a6fc4b1'])
cold = content('state-cold', ['kura-core iF  half-configured ' + VER, 'The following packages are only half configured', 'fence: ' + FENCE,
               'kura.service: unit-file=enabled load=loaded active=inactive mainpid=0 nrestarts=0', 'kura-key-recovery: inactive',
               'agent service: MainPID=0 ActiveState=inactive UnitFileState=disabled', 'encryption key: 7ab7fd347a6fc4b1',
               'D-Bus id changed across the cold boot', 'AssertResult=no'])
resume = content('install-b', ['[resume] dpkg --configure kura-core', 'Finished. KURA has been installed to /opt/eclipse/kura.',
                'Kura encryption key is provisioned privately; existing encrypted data was not reencrypted.',
                'CONFIGURED install /opt/eclipse/kura_6.0.0-SNAPSHOT_linux', 'dpkg-configure-core=0'])
rest = content('install-b-3', ['kura-core is already installed: the first attempt of this part ran the configure successfully',
               'fence: absent', 'the installer log at the kill ends with: PREPARED install', 'kura_core_install_', 'READY install /opt/eclipse/kura_6.0.0-SNAPSHOT_linux',
               'the resume reached READY', 'kura.service: unit-file=enabled', 'Kura before the installer\'s last step: inactive', 'key service: active active',
               '[3/5 rest] install the four addon packages', 'Installing Kura networking...', 'Kura networking installation completed.',
               'Kura Management UI addon installation completed.', 'Kura Deployment addon installation completed.',
               'PACKAGE-PAYLOAD kura-core verified=233', 'PACKAGE-SET 563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa', '[4/5] initialize, stop units, authorize-kura-peer, authorize-enrollment-reader', '== install done ==', 'active'])
content('installed-main', ['Java Main ', 'Recovery HTTPS 200', 'Root 44:14075265'])
content('agent-status', ["Agent {'state': 'APPLIED', 'currentReadiness': 'READY'"])
final = content('final-state', ['kura-core installed ' + VER, 'kura-deployment installed', 'kura-management-agent installed',
                'kura-management-ui installed', 'kura-networking installed', 'kura-wires installed', 'audit-end', 'fence: absent',
                'Registry=networking,management-ui,deployment,wires', 'Root 44:14075265'])
assert final.count(' installed ') == 6
content('main-after-cold', ['Java Main ', 'Recovery HTTPS 200', 'Root 44:14075265'])
content('agent-after-cold', ["Agent {'state': 'APPLIED', 'currentReadiness': 'READY'"])
assert log('guest', 'installer-log-at-the-kill').rstrip().endswith('PREPARED install /opt/eclipse/kura_6.0.0-SNAPSHOT_linux')
assert 'READY install' not in log('guest', 'installer-log-at-the-kill')
assert len(set(log('guest', n) for n in ('dbus.killed', 'dbus.cold'))) == 2
logs = sorted(n for n in os.listdir(os.path.join(ev, 'guest', 'var', 'log')) if n.startswith('kura_core_install_'))
assert logs == ['kura_core_install_20261207003622.log', 'kura_core_install_20261207003629.log', 'kura_core_install_20261207003644.log']
assert 'READY install' in log('guest', 'var', 'log', logs[2]) and 'READY install' not in log('guest', 'var', 'log', logs[1])
for needle in ('removed container yofc-core-install-interrupt-r365-20261207', 'no container of this round is running',
               'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('container-removed.log'), needle
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
content('copy-out', ['guest files copied: 25', 'no package file was copied'])
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R365: on the release set a fresh Core install killed in postinst at PREPARED stayed half-configured behind '
      'the fence across a cold boot; dpkg --configure resumed to READY without rerunning the installer and the '
      'remaining installer steps plus a second cold boot gave a legal Main and an APPLIED/READY Agent; 6/12')
