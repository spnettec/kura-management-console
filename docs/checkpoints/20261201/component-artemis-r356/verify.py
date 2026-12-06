#!/usr/bin/env python3
"""R356: on the release set, Artemis passed the interrupted install, the same-Root cold boot, the resumed
configure, the unpacked state across a cold boot, the in-place downgrade and the in-place upgrade with a cold boot.
Read-only: reads the recorded logs and the lists copied out of the guest."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
# The Root inode is stable; the device number is host mount numbering and changes between boots (R323 saw the same).
INODE = '13997560'
OLD = '1.0.0~git20261128175722.29af8b9-1'
NEW = '1.0.0~git20261206175730.29af8b9-356'


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


for name in ('exit-codes.tsv', os.path.join('..', 'first-run', 'exit-codes.tsv')):
    rows = [line.split('\t') for line in open(os.path.normpath(os.path.join(ev, name)), encoding='utf-8').read().splitlines() if line]
    assert rows and all(rc == '0' for _, rc in rows), name
passed = [line.split('\t')[0] for line in log('exit-codes.tsv').splitlines() if line]
for step in ['install-purge-clean', 'install-interrupt', 'install-verify', 'install-cold-check', 'install-cold-main',
             'install-resume', 'install-resumed-main', 'u-purge-clean', 'u-unpack', 'u-unpacked-main', 'u-cold-check',
             'u-cold-main', 'u-configure', 'u-configured-main', 'u-downgrade', 'u-downgraded-main']:
    assert passed.count('artemis-' + step) == 1, step
for step in ['upgrade-baseline', 'upgrade', 'upgraded-main', 'upgrade-cold-final', 'upgrade-cold-main']:
    assert passed.count('artemis-' + step) == 1, step
for step in ['base-versions', 'maintainer-scripts', 'artemis-staged', 'artemis-installed', 'addon-install-scripts',
             'successor-staged', 'identity-anchor', 'registry-installed', 'installed-main', 'final-state', 'final-main',
             'protected-before', 'protected-after', 'park', 'container-removed']:
    assert passed.count(step) == 1, step

content('artemis-install-purge-clean', ['clean-purge=0', 'retained successor is newer'])
content('artemis-install-interrupt', ['dpkg-i-with-registry-lock-held=1 status=install ok half-configured',
                                      'interruption=install ok half-configured',
                                      'payload on disk identical to the configured package',
                                      'registry entry absent; audit rows 4', 'original records unchanged'])
content('artemis-install-verify', ['payload on disk identical to the configured package; registry entry absent',
                                   'Audit-rows=4', 'Agent APPLIED READY', 'launcher deferring artemis (in this boot'])
content('artemis-install-cold-check', ['payload unchanged across the cold boot', 'D-Bus id changed across the cold boot',
                                       'Agent APPLIED READY', 'launcher deferring artemis (after'])
content('artemis-install-cold-main', ['Recovery HTTPS 200', 'Java Main '])
content('artemis-install-resume', ['same-root-dpkg-configure=0', 'payload identical after configure',
                                  'registry entries as before the round', 'original records unchanged'])
content('artemis-u-purge-clean', ['clean-purge=0', 'purged-clean'])
content('artemis-u-unpack', ['install ok unpacked', 'payload on disk identical to the configured package',
                             'registry entry absent; audit rows 4', 'original records unchanged',
                             'launcher deferring artemis (in this boot'])
content('artemis-u-cold-check', ['install ok unpacked', 'payload unchanged across the cold boot',
                                 'D-Bus id changed across the cold boot', 'Agent APPLIED READY',
                                 'launcher deferring artemis (after'])
content('artemis-u-configure', ['dpkg-configure=0', 'payload identical after configure', 'registry entries as before the round'])
content('artemis-u-downgrade', ['downgrade-dpkg=0', 'warning: downgrading kura-artemis (' + NEW + ') to (' + OLD + ')',
                               'payload identical to the original package after downgrade', 'original records unchanged'])
for step in ['install-resumed-main', 'u-configured-main', 'u-downgraded-main', 'upgraded-main', 'upgrade-cold-main']:
    text = log('artemis-%s.log' % step)
    assert 'Recovery HTTPS 200' in text and 'Java Main ' in text and ':13997560' in text, step
content('artemis-upgrade-baseline', ['artemis-r356.deb: OK', 'successor version is greater', 'old payload: 10 files, 1 links'])
upgrade = content('artemis-upgrade', ['over (' + OLD + ')', 'same-root-successor-dpkg-install=0', 'registry entries unchanged',
                                      'same payload paths and links', 'byte-identical files 7 of 10; differing:',
                                      'original records unchanged', 'Agent APPLIED READY'])
assert all(line.strip().endswith('.jar') for line in upgrade.split('byte-identical files')[1].splitlines() if line.startswith('  /'))
cold = content('artemis-upgrade-cold-final', ['kura-artemis installed ' + NEW,
                                              'registry entries unchanged after the upgrade and the cold boot',
                                              'original records unchanged after the cold boot',
                                              'payload identical to the state right after the upgrade',
                                              ':%d' % 0 if False else ':13997560'])
# The four "deferring" lines that the broad counter saw in this check belong to the unpacked round BEFORE the
# upgrade: they are journal entries of the whole container lifetime, not of the cold boot that follows the upgrade.
verbatim = [line for line in cold.splitlines() if 'deferring its bundles' in line]
assert len(verbatim) == 4 and all("Debian sibling 'artemis' is not configured" in line for line in verbatim), verbatim
assert all(' 18:13:' in line for line in verbatim), verbatim
assert os.path.getmtime(os.path.join(ev, 'artemis-u-unpacked-main.log')) < os.path.getmtime(os.path.join(ev, 'artemis-upgrade-baseline.log'))

for step in ['final-main', 'installed-main', 'artemis-u-unpacked-main', 'artemis-u-cold-main', 'artemis-install-cold-main']:
    assert 'Recovery HTTPS 200' in log(step + '.log'), step
guest = os.path.join(ev, 'guest', 'kura-artemis')
for phase in ('i', 'u'):
    before = open(os.path.join(guest, 'dbus.before-' + phase)).read()
    after = open(os.path.join(guest, 'dbus.cold-' + phase)).read()
    assert before != after and 'data":["' in before and 'data":["' in after, phase
assert open(os.path.join(guest, 'i-cold.payload')).read() == open(os.path.join(guest, 'i-on-disk.payload')).read()
assert open(os.path.join(guest, 'u-unpacked.payload')).read() == open(os.path.join(guest, 'u-cold.payload')).read()
assert open(os.path.join(guest, 'u-seed.payload')).read() == open(os.path.join(guest, 'u-downgraded.payload')).read()
assert open(os.path.join(guest, 'up-new.hashes')).read() == open(os.path.join(guest, 'up-cold.hashes')).read()
assert open(os.path.join(guest, 'up-old.paths')).read() == open(os.path.join(guest, 'up-new.paths')).read()

final = log('final-state.log')
assert 'kura-artemis installed ' + NEW in final and 'audit-end' in final and 'snapshots-unchanged-since-install' in final
assert final.count(' installed ') == 7 and ':13997560' in final
assert 'flock-waits 1' in log('addon-install-scripts.log') and 'kura_artemis_install.sh' in log('addon-install-scripts.log')
first_run = os.path.join(here, 'first-run')
assert 'BUILD SUCCESS' in open(os.path.join(first_run, 'build-kura-artemis-offline.log'), encoding='utf-8').read()
assert open(os.path.join(first_run, 'build-kura-artemis-revision')).read().strip().startswith('29af8b9')
assert log('build-kura-artemis-sha256').strip().startswith('24c2b9c5b4e9')
for name in ('diff-docker-sorted.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(name).strip() == '', name
assert 'removed container yofc-component-artemis-r356e-20261207' in log('container-removed.log')

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R356: on the release set, Artemis passed the interrupted install, the cold resume, the unpacked state across '
      'a cold boot, the downgrade and the in-place upgrade with a cold boot; 6/12')
