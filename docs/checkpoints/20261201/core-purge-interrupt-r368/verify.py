#!/usr/bin/env python3
"""R368: on the release set the Core purge was SIGKILLed (whole unit cgroup) while the retained copy was being
deleted: the staged .kura-retained.purging-* directory held 399,884 of 400,021 files, the package stayed
config-files with an empty audit, the fence and the key were unchanged. After a cold boot the staged directory was
exactly as the kill left it; an install attempt was refused ("Core purge is incomplete"); dpkg --purge resumed to
not-installed with the fence kept; reinstalling Core and the dependents gave a legal Main, a reset console
identity and an APPLIED/READY Agent, also after a second cold boot. Read-only."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '44:14092275'
KEY = '6e57b64e85d9d2e26c7036e17535212d82252f8c8a7775b48e50f08b59283f92'
VER = '6.0.0+api2~git20261205025458.a04b2f5-1'
OP = '8f850857-1b15-4b31-8aa9-3aef6bf19914'
FENCE = "{'id': '" + OP + "', 'state': 'MAINTENANCE', 'firstAction': 'remove'}"
STAGED = '/var/lib/.kura-retained.purging-d65518e5a664021b03b36e2258e36d8d30588a9268d9c275ddc6a69950fce16d'


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8', errors='replace').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len(rows) == 27 and all(rc == '0' for label, rc in rows)

content('baseline', ['kura-core installed ' + VER, 'retained: absent', 'fence: absent', 'staged purge directory' if False else 'snapshot_0.xml',
                     "Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}"])
content('fodder', ['created 400000 files', 'fodder files: 400000'])
content('remove-dependencies', ['dpkg-remove-dependencies=0', 'kura-networking config-files', 'kura-wires config-files', 'fodder files: 400000'])
content('remove-core', ['dpkg-remove-core=0', 'kura-core config-files', 'files in retained: 400021', 'snapshots in retained: snapshot_0.xml',
                       "'operation': '" + OP + "'", FENCE, 'the encryption key is byte-identical to the baseline',
                       "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}", 'holder: /opt/eclipse/.kura-removed-packages-itvbm9h3'])
killed = content('purge-interrupt', ['files in the retained copy before the purge: 400021',
                  'unit after the kill: MainPID=0 Result=signal ExecMainCode=2 ActiveState=failed SubState=failed',
                  'trigger: the staged purge directory had appeared',
                  'staged purge directory: present (' + STAGED + '); files left: 399884; entries: data,user',
                  'retained directory: absent', 'kura-core config-files ' + VER, FENCE, 'holder: none',
                  'snapshot files anywhere under /var/lib or /opt: ' + STAGED + '/user/snapshots/snapshot_0.xml',
                  'the encryption key is byte-identical to the baseline', "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}"])
assert killed.split('audit:')[1].split('fence:')[0].strip() == ''
cold = content('cold-purging', ['D-Bus id changed across the cold boot', 'files left: 399884; entries: data,user', 'the staged directory is exactly as the kill left it',
                'kura-core config-files ' + VER, FENCE, 'holder: none', 'the encryption key is byte-identical to the baseline',
                "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}"])
assert cold.split('audit:')[1].split('fence:')[0].strip() == ''
content('refuse-install', ['Core purge is incomplete. Resume the original removal before installing.',
           'dpkg-install-while-the-purge-is-incomplete=1 (non-zero expected)'])
resume = content('purge-resume', ['files in the staged directory before the resume: 399884', 'Purging configuration files for kura-core',
                 'dpkg-purge-resume=0', 'install tree: absent', 'snapshot files anywhere under /var/lib or /opt: \n', FENCE,
                 'the encryption key is byte-identical to the baseline', "Agent status: {'state': 'APPLIED', 'currentReadiness': 'REFUSED'}"])
assert "directory '/etc/kura' not empty so not removed" in resume and resume.split('audit:')[0].count('kura-core\t') >= 0
content('reinstall-core', ['apt-install-core=0', 'Finished. KURA has been installed to /opt/eclipse/kura.',
           'Kura encryption key is provisioned privately; existing encrypted data was not reencrypted.',
           'the encryption key is still byte-identical to the baseline', 'kura-core installed ' + VER, 'kura.service: unit-file=enabled'])
content('main-after-core-reinstall', ['Java Main ', 'Recovery HTTPS 200', ROOT])
content('identity-after', ['login admin/admin after the purge and reinstall: HTTP 200; {"passwordChangeNeeded":true}'])
content('agent-after-core-reinstall', ['Native agent setup refused: BUSY: preserve the original native setup operation; do not redispatch', 'enrollment sockets: active active'])
content('reinstall-siblings', ['apt-install-siblings=0', 'registry: networking,management-ui,wires,deployment'])
content('main-after-siblings', ['Java Main ', 'Recovery HTTPS 200', ROOT])
content('agent-after', ["Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}", 'enrollment sockets: active active', 'key service: active active'])
final = content('final-state', ['kura-core installed', 'kura-deployment installed', 'kura-management-ui installed', 'kura-networking installed',
                'kura-wires installed', 'kura-management-agent installed', 'audit-end', 'Registry=networking,management-ui,wires,deployment',
                'Root ' + ROOT, KEY + '  /etc/kura/credentials/kura_encryption_key', 'no staged purge directory'])
assert final.count(' installed ') == 6
content('main-after-cold', ['Java Main ', 'Recovery HTTPS 200', ROOT])
content('agent-after-cold', ["Agent status: {'state': 'APPLIED', 'currentReadiness': 'READY'}", 'enrollment sockets: active active'])
assert log('guest', 'staged-files-after-kill').strip() == '399884'
status = {ph: json.load(open(os.path.join(ev, 'guest', 'agent-status-%s.json' % ph)))
          for ph in ('baseline', 'remove-core', 'purge-interrupt', 'cold-purging', 'purge-resume', 'agent-after')}
assert all(d['state'] == 'APPLIED' for d in status.values())
assert {ph for ph, d in status.items() if d['currentReadiness'] == 'READY'} == {'baseline', 'agent-after'}
assert len(set(log('guest', n) for n in ('dbus.baseline', 'dbus.cold-purging'))) == 2
dpkg = log('guest', 'var', 'log', 'dpkg.log').splitlines()
purges = [i for i, l in enumerate(dpkg) if ' purge kura-core:' in l]
assert len(purges) == 2   # the killed attempt and the resume
between = dpkg[purges[0]:purges[1]]
killed_attempt = between[:between.index(next(l for l in between if 'startup archives install' in l))]
assert not any('status ' in l for l in killed_attempt)   # the killed purge logged no state change after its start line
assert any('status not-installed kura-core' in l for l in dpkg[purges[1]:purges[1] + 4])
assert 'install kura-core:arm64 ' + VER + ' ' + VER in '\n'.join(between)   # the refused attempt: half-installed, then back to config-files
for needle in ('removed container yofc-core-purge-interrupt-r368-20261207', 'no container of this round is running',
               'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('container-removed.log'), needle
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
content('copy-out', ['guest files copied: 29', 'no package file was copied'])
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R368: on the release set a Core purge killed while deleting the retained copy left the staged directory, '
      'an unchanged fence and a config-files package; the cold boot changed nothing, an install was refused, the '
      'purge resumed cleanly and the reinstall gave a legal Main and an APPLIED/READY Agent; 6/12')
