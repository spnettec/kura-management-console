#!/usr/bin/env python3
"""R364: on the release set, the in-place upgrade of the six sibling packages (Triton, yofc-runtime, Camel,
OPC UA, Cloud, Container) to their same-commit successors was interrupted in the postinst (registry lock held), cold-booted in
the half-configured state and finished with dpkg --configure; each package was then put back at its release
version. For every package: dpkg stopped with an error, the package stayed half-configured at the successor
version with the successor payload on disk, the registry and the original records did not change, the launcher
deferred the package's bundles in the new Main invocation (Deployment: Main gated), and configure/downgrade
left exactly one registry entry, an empty audit and a legal Main. Read-only."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROWS = [('triton', 'kura-triton', '7642e95'), ('yofc-runtime', 'kura-yofc-runtime', 'b48f7ea'),
        ('camel', 'kura-camel', '9ec44ad'), ('opcua', 'kura-opcua', '31c6363'),
        ('cloud', 'kura-cloud', '6344527'), ('container', 'kura-container', 'f5e7571')]


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len({label for label, rc in rows}) == len(rows)
assert {label for label, rc in rows if rc != '0'} == {'stage', 'installed-main'}
assert len(rows) == 71 and len([label for label, rc in rows if rc == '0']) == 69, len(rows)

content('extra-packages', ['kura-triton installed', 'kura-yofc-runtime installed', 'kura-camel installed',
                           'kura-opcua installed', 'kura-cloud installed', 'kura-container installed',
                           'Registry=networking,management-ui,deployment,wires,triton,yofc-runtime,camel,opcua,cloud,container'])
content('successors-staged', ['-325', 'OK'] + ['successor' for _ in range(6)])
for name, pkg, commit in ROWS:
    content(name + '-baseline', ['successor version is greater than the release version', 'Agent APPLIED READY',
                                 'entries for %s: 1' % name])
    text = content(name + '-interrupt', ['interrupted-dpkg-install=1', 'addon installation failed.',
                                         'installed %s package post-installation script subprocess returned error exit status 1' % pkg,
                                         'Unpacking %s (' % pkg, 'over (', 'payload on disk at the successor:',
                                         'entries for %s: 1' % name, 'audit rows: 4',
                                         'The following packages are only half configured',
                                         'interrupt: original records unchanged', 'Agent APPLIED READY'])
    assert commit in text
    cold = content(name + '-cold-check', ['D-Bus id changed across the cold boot', 'payload unchanged across the cold boot',
                                          'entries for %s: 1' % name, 'audit rows: 4', 'cold-check: original records unchanged',
                                          'Agent APPLIED READY'])
    if name != 'deployment':
        assert "launcher lines naming %s in this Main invocation: 1; gate assertion present: no" % name in cold
        content(name + '-cold-main', ['Java Main ', 'Recovery HTTPS 200'])
    else:
        assert 'AssertPathExists=!/' in cold
        assert 'kura.service: MainPID=0 ControlPID=0 NRestarts=0 ActiveState=inactive UnitFileState=enabled' in cold
        content(name + '-cold-main', ['kura.service enabled, inactive, MainPID 0, ControlPID 0, NRestarts 0; Main gate assertion present',
                                      'Recovery HTTPS 200'])
    content(name + '-configure', ['dpkg-configure=0', 'addon installation completed.', 'registry entries as before the round',
                                  'payload identical after the configure', 'configure: original records unchanged'])
    content(name + '-main', ['Java Main ', 'Recovery HTTPS 200'])
    content(name + '-settled', ['launcher lines naming %s in this Main invocation after 20 s: 0; all deferring lines: 0' % name])
    content(name + '-downgrade', ['downgrade-dpkg=0', 'dpkg: warning: downgrading %s (' % pkg,
                                  'registry entries as before the round', 'payload identical to the release package before the round',
                                  'downgrade: original records unchanged'])
    content(name + '-downgraded-main', ['Java Main ', 'Recovery HTTPS 200'])
final = content('final', ['D-Bus id changed across the final cold boot', 'registry entries as at the start of the round',
                          'deferring lines in this Main invocation: 0', 'Agent APPLIED READY',
                          'Registry=networking,management-ui,deployment,wires,triton,yofc-runtime,camel,opcua,cloud,container'])
assert final.count('back at the release version; one registry entry for ') == 6
content('final-main', ['Java Main ', 'Recovery HTTPS 200'])
status = json.load(open(os.path.join(ev, 'guest', 'kura-triton', 'status-final.json')))
assert status['state'] == 'APPLIED' and status['currentReadiness'] == 'READY', status
for name, pkg, commit in ROWS:
    for phase in ('baseline', 'interrupt', 'cold-check'):
        status = json.load(open(os.path.join(ev, 'guest', pkg, 'status-%s.json' % phase)))
        assert status['state'] == 'APPLIED' and status['currentReadiness'] == 'READY', (pkg, phase, status)
    g = os.path.join(ev, 'guest', pkg)
    assert open(os.path.join(g, 'baseline.payload')).read() == open(os.path.join(g, 'downgraded.payload')).read(), pkg
    assert open(os.path.join(g, 'half-configured.payload')).read() == open(os.path.join(g, 'cold.payload')).read() == open(os.path.join(g, 'configured.payload')).read(), pkg
    if open(os.path.join(g, 'baseline.payload')).read() == open(os.path.join(g, 'half-configured.payload')).read():
        assert pkg == 'kura-yofc-runtime', pkg   # its successor ships the same third-party jars byte for byte
    assert len(set(open(os.path.join(g, n)).read() for n in ('dbus.baseline', 'dbus.cold'))) == 2, pkg
content('copy-out', ['guest files copied: 150', 'no package file was copied'])
content('container-removed', ['removed container yofc-sibling-upgrade-interrupt-r364-20261207', 'no container of this round is running',
                              'orbstack VMs identical', 'parallels VMs identical'])
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R364: on the release set, the six sibling packages passed interrupted in-place upgrade -> cold boot in the '
      'half-configured state (launcher deferral or Main gate) -> dpkg --configure -> downgrade to the release '
      'version, with the registry and the original records unchanged throughout; 6/12')
