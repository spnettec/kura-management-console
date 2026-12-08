"""R385, read-only: the release tags of kura and kura-networking point at the R379 and R380 commits, locally and on the
fork; the upstreams do not carry the tag; the manifest names the same objects and packages; the package comparisons
say what the moved tags change against the previous release packages."""
import hashlib
import json
import os
import re
import subprocess

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ws = '/Users/heyoulin/iot-kura-develop/git'
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()
codes = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l)
assert len(codes) == 10 and all(c == '0' for c in codes.values()), codes
objects = log('tag-objects.txt')
before, after = objects.split('repository kura (after)')[0], 'repository kura (after)' + objects.split('repository kura (after)')[1]
assert 'tag object: ce94e3dd706786d9863578f158d0d62d76e771a1' in before and 'tag commit: 9b62139d88609a667d60f661d5be66bef8db03c2' in before
assert 'tag object: 0b009e5b51f322ee1637654d897f5df064cee2e6' in before and 'tag commit: 729c66146d911cda1d5c35573c3cdc13fa49c740' in before
assert 'tag object: 2710be499b87b54dc5892c17261271311cbc9107' in after and 'tag commit: 1a23894fa9157b809fbe60a3d2e139d47ef68e6d' in after
assert 'tag object: 9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed' in after and 'tag commit: 5f8d68f86163e27791d58cfd80fcd79e92f9502d' in after
assert after.count('tag type: tag') == 7 and after.count('dirty: 1') == 1          # the console carried the uncommitted R384 checkpoint
assert '2710be499b87b54dc5892c17261271311cbc9107\trefs/tags/v2026.12.0-yofc\n1a23894fa9157b809fbe60a3d2e139d47ef68e6d\trefs/tags/v2026.12.0-yofc^{}\n' in log('remote-kura.log')
assert '9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed\trefs/tags/v2026.12.0-yofc\n5f8d68f86163e27791d58cfd80fcd79e92f9502d\trefs/tags/v2026.12.0-yofc^{}\n' in log('remote-networking.log')
assert log('upstream-kura.log') == '' and log('upstream-networking.log') == ''
shas = dict(line.split('  ')[::-1] for line in log('deb-sha256.txt').strip().splitlines())
assert shas['undefined-pid-r379/artifacts/kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb'] == 'fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535'
assert shas['firewall-disposition-r380/artifacts/networking-r380.deb'] == 'b0dbb2d85ae2f36739ca0f393c5eb92d7c61a1e2137ef6d49cf4bb28bede31b3'
for rel, digest in shas.items():
    with open(os.path.join(ws, '.management-restart-20261201', rel), 'rb') as f:
        assert hashlib.sha256(f.read()).hexdigest() == digest, rel
core = log('core-deb-compare.txt'); net = log('networking-deb-compare.txt')
assert 'File counts: new 659, release 659; only in new 0; only in release 0' in core and 'identical files 612; differing files 47 (jar 45)' in core
assert 'jars whose entries differ beyond MANIFEST.MF: 3 of 45' in core and 'ConfigurationServiceImpl$AdmittedUpdate.class' in core and 'ConfigurationRestService.class' in core
assert 'File counts: new 52, release 52; only in new 0; only in release 0' in net and 'identical files 31; differing files 21 (jar 10)' in net
assert 'jars whose entries differ beyond MANIFEST.MF: 2 of 10' in net and 'kura_firewall_boot.py' in net and './opt/eclipse/kura/bin/firewall' in net
manifest = json.load(open(os.path.join(here, '..', '..', '..', 'releases', 'v2026.12.0-yofc', 'manifest.json')))
CORE_R385 = dict(tagObject='2710be499b87b54dc5892c17261271311cbc9107', revision='1a23894fa9157b809fbe60a3d2e139d47ef68e6d', debSha256='fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535')
core_now = manifest['components']['core']
if (core_now['tagObject'], core_now['revision'], core_now['deb']['sha256']) != (CORE_R385['tagObject'], CORE_R385['revision'], CORE_R385['debSha256']):
    # R399 moved the kura tag on (to 995be9ce0b): this checkpoint's state is then on record as that amendment's `previous`
    later = [a for a in manifest['amendments'] if a.get('repository') == 'kura' and a['previous']['tagObject'] == CORE_R385['tagObject']]
    assert len(later) == 1 and later[0]['previous']['deb']['sha256'] == CORE_R385['debSha256'], later
# R388 moved the kura-networking tag on (to 3b40be2): this checkpoint's state is then on record as that amendment's `previous`
NETWORKING_R385 = dict(tagObject='9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed', revision='5f8d68f86163e27791d58cfd80fcd79e92f9502d', debSha256='b0dbb2d85ae2f36739ca0f393c5eb92d7c61a1e2137ef6d49cf4bb28bede31b3')
def networking_now():
    c = manifest['components']['networking']
    return dict(tagObject=c['tagObject'], revision=c['revision'], debSha256=c['deb']['sha256'])
if networking_now() == NETWORKING_R385:
    pass
else:
    later = [a for a in manifest['amendments'] if a.get('repository') == 'kura-networking' and a['previous']['tagObject'] == NETWORKING_R385['tagObject']]
    assert len(later) == 1 and later[0]['previous']['deb']['sha256'] == NETWORKING_R385['debSha256'], later
assert manifest['lastAmended'] == '2026-12-08' and len(manifest['amendments']) >= 3 and all(a['kind'] == 'tag-moved' for a in manifest['amendments'])
assert [a['repository'] for a in manifest['amendments'][:3]] == ['kura', 'kura', 'kura-networking']
for repo, commit, component in (('kura', '1a23894fa9157b809fbe60a3d2e139d47ef68e6d', 'core'), ('kura-networking', '5f8d68f86163e27791d58cfd80fcd79e92f9502d', 'networking')):
    current = subprocess.run(['git', '-C', os.path.join(ws, repo), 'rev-parse', 'v2026.12.0-yofc^{commit}'], capture_output=True, text=True).stdout.strip()
    if current != commit:          # moved on by a later user decision; the chain of amendments must lead from this commit to the tag
        chain = [commit]
        while chain[-1] != current:
            moves = [i for i, a in enumerate(manifest['amendments']) if a.get('repository') == repo and a['previous']['revision'] == chain[-1]]
            assert len(moves) == 1, (repo, chain, current)
            i = moves[0]
            chain.append(manifest['amendments'][i + 1]['previous']['revision'] if any(x.get('repository') == repo for x in manifest['amendments'][i + 1:]) else manifest['components'][component]['revision'])
        assert len(set(chain)) == len(chain), (repo, chain)
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R385: the release tags of kura and kura-networking point at the R379 and R380 commits on the fork (not on the '
      'upstreams); the manifest names the same objects and packages; the package comparisons are on record; 8/12')
