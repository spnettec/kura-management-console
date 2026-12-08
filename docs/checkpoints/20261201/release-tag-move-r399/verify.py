"""R399, read-only: the release tag of kura points at 995be9ce0b (the staged recovery input fixes) locally and on the
fork; the upstream does not carry the tag; the other six tags are untouched; the manifest names the same object and
package and records the move; the package comparison and the four-gateway verification of this set are on record."""
import hashlib, json, os, subprocess
here = os.path.dirname(os.path.abspath(__file__)); ev = os.path.join(here, 'evidence'); ws = '/Users/heyoulin/iot-kura-develop/git'
def log(name): return open(os.path.join(ev, name), encoding='utf-8').read()
codes = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l)
assert set(codes) == {'fetch-kura', 'deb-sha256', 'tag-kura', 'push-kura', 'remote-kura', 'upstream-kura'} and all(c == '0' for c in codes.values()), codes
REV, TAG = '995be9ce0b28faa2496b8035b69e47a5eafa9e24', '2cfce5079f02732e0195e34b49c44bcdaa7e8aa4'
objects = log('tag-objects.txt')
def block(repo, when):
    start = objects.index('repository %s (%s)' % (repo, when)); end = objects.find('\nrepository ', start + 1)
    return objects[start:end if end >= 0 else None]
b, a = block('kura', 'before'), block('kura', 'after')
assert 'tag object: 2710be499b87b54dc5892c17261271311cbc9107' in b and 'tag commit: 1a23894fa9157b809fbe60a3d2e139d47ef68e6d' in b and 'HEAD: ' + REV in b
assert 'tag object: ' + TAG in a and 'tag commit: ' + REV in a and 'HEAD: ' + REV in a and 'tag type: tag' in a and 'dirty: 0' in a
assert subprocess.run(['git', '-C', os.path.join(ws, 'kura'), 'rev-parse', 'v2026.12.0-yofc^{commit}'], capture_output=True, text=True).stdout.strip() == REV
for repo in ('kura-networking', 'kura-management-agent', 'kura-management-ui', 'kura-deployment', 'kura-wires', 'kura-management-console'):
    bb, aa = block(repo, 'before'), block(repo, 'after')
    assert bb.split('tag object: ')[1].split('\n')[0] == aa.split('tag object: ')[1].split('\n')[0] and bb.split('tag commit: ')[1].split('\n')[0] == aa.split('tag commit: ')[1].split('\n')[0], repo
assert log('remote-kura.log').split() == [TAG, 'refs/tags/v2026.12.0-yofc', REV, 'refs/tags/v2026.12.0-yofc^{}'] and log('upstream-kura.log') == ''
sha = log('deb-sha256.log')
assert '7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9' in sha and 'fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535' in sha
m = json.load(open(os.path.join(ws, 'kura-management-console/docs/releases/v2026.12.0-yofc/manifest.json'), encoding='utf-8'))
core = m['components']['core']
assert (core['tagObject'], core['revision'], core['repositoryHeadAtTagging']) == (TAG, REV, REV)
assert core['deb']['file'] == 'kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb' and core['deb']['sha256'] == '7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9'
assert core['deb']['artifactSource'].endswith('recovery-input-unit-r396/artifacts/kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb')
last = m['amendments'][-1]
assert last['repository'] == 'kura' and last['kind'] == 'tag-moved' and last['date'] == '2026-12-08' and last['previous']['revision'] == '1a23894fa9157b809fbe60a3d2e139d47ef68e6d'
assert last['previous']['deb']['sha256'] == 'fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535' and last['previous']['tagObject'] == '2710be499b87b54dc5892c17261271311cbc9107'
assert len(m['amendments']) == 6 and m['verification']['currentReleaseSet']['round'] == 'R397' and m['lastAmended'] == '2026-12-08'
assert m['notes'][-1].startswith('2026-12-08（第三次）')
cmp = open(os.path.join(here, '..', 'recovery-input-r392', 'build-4-995be9ce', 'evidence', 'core-deb-compare.txt')).read()
assert '## File counts: new 659, release 659; only in new 0; only in release 0' in cmp and 'identical files 610; differing files 49 (jar 45)' in cmp and 'jars whose entries differ beyond MANIFEST.MF: 0 of 45' in cmp
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R399: the release tag of kura points at 995be9ce0b on the fork (not on the upstream); the other six tags are '
      'untouched; the manifest names the same object and package and records the move; the set passed R396 and R397; 8/12')
