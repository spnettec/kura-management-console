"""R388, read-only: the release tags of kura-networking and kura-management-agent point at the R386 and R335/R387 commits,
locally and on the fork; the upstream of kura-networking does not carry the tag; the other five tags are untouched; the
manifest names the same objects and packages; the package comparisons and the source-manifest check of the agent
package are on record."""
import hashlib
import json
import os
import subprocess

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ws = '/Users/heyoulin/iot-kura-develop/git'
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()
codes = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l)
WANT_STEPS = {'fetch-networking', 'fetch-agent', 'deb-sha256', 'compare-networking', 'compare-agent', 'tag-networking', 'tag-agent',
              'push-networking', 'push-agent', 'remote-networking', 'remote-agent', 'upstream-networking', 'agent-source-check', 'console-image-inputs'}
assert set(codes) == WANT_STEPS and all(c == '0' for c in codes.values()), codes
NET_TAG, NET_REV = '6a740b855dec9df3f81a6067b8aa17be9aab5901', '3b40be29216f284e3d10f9bc8361305f4b711a97'
AG_TAG, AG_REV = '75fa4ca7aa4900e4d7c5c18bd1013c3eace15d19', '23508cac83e678c2b5d32f1b9d6f611d82814b7b'
objects = log('tag-objects.txt')
def block(repo, when):
    start = objects.index('repository %s (%s)' % (repo, when))
    end = objects.find('\nrepository ', start + 1)
    return objects[start:end if end >= 0 else None]
for repo, tag_object, rev, before_tag, before_rev in (('kura-networking', NET_TAG, NET_REV, '9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed', '5f8d68f86163e27791d58cfd80fcd79e92f9502d'),
                                                     ('kura-management-agent', AG_TAG, AG_REV, '0b8930cbcc3b62a735dbab358d4c55a38c51a77f', '017f79922f0fc1244cb0e2ec28c969514d696f4f')):
    b, a = block(repo, 'before'), block(repo, 'after')
    assert 'tag object: %s' % before_tag in b and 'tag commit: %s' % before_rev in b and 'tag type: tag' in b, repo
    assert 'tag object: %s' % tag_object in a and 'tag commit: %s' % rev in a and 'HEAD: %s' % rev in a and 'tag type: tag' in a and 'dirty: 0' in a, repo
    current = subprocess.run(['git', '-C', os.path.join(ws, repo), 'rev-parse', 'v2026.12.0-yofc^{commit}'], capture_output=True, text=True).stdout.strip()
    assert current == rev, (repo, current)
for repo in ('kura', 'kura-management-ui', 'kura-deployment', 'kura-wires', 'kura-management-console'):
    b, a = block(repo, 'before'), block(repo, 'after')
    assert 'tag object:' in b and b.split('tag object: ')[1].split('\n')[0] == a.split('tag object: ')[1].split('\n')[0], repo
    assert b.split('tag commit: ')[1].split('\n')[0] == a.split('tag commit: ')[1].split('\n')[0], repo
assert log('remote-networking.log').split() == [NET_TAG, 'refs/tags/v2026.12.0-yofc', NET_REV, 'refs/tags/v2026.12.0-yofc^{}']
assert log('remote-agent.log').split() == [AG_TAG, 'refs/tags/v2026.12.0-yofc', AG_REV, 'refs/tags/v2026.12.0-yofc^{}']
assert log('upstream-networking.log') == ''
sha = log('deb-sha256.log')
for digest, name in (('6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68', 'networking-r386.deb'), ('b0dbb2d85ae2f36739ca0f393c5eb92d7c61a1e2137ef6d49cf4bb28bede31b3', 'networking-r380.deb'),
                   ('8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3', 'kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb'),
                   ('8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a', 'kura-management-agent_0.1.0~r289.017f799-1_arm64.deb')):
    assert digest + '  ' in sha and any(l.endswith('/' + name) and l.startswith(digest) for l in sha.splitlines()), name
net = log('networking-deb-compare.txt')
assert '## File counts: new 52, release 52; only in new 0; only in release 0' in net
assert '## Byte comparison: identical files 32; differing files 20 (jar 10); mode/owner differences 0' in net
assert 'kura_firewall_boot.py' in net and 'jars whose entries differ beyond MANIFEST.MF: 0 of 10' in net
assert sum(1 for l in net.splitlines() if 'non-jar differing:' in l and '-provider.json' in l) == 9        # the nine package digests that follow the rebuilt jars
ag = log('agent-deb-compare.txt')
assert '## File counts: new 24, release 24; only in new 0; only in release 0' in ag
assert '## Byte comparison: identical files 22; differing files 2 (jar 0); mode/owner differences 0' in ag
assert './usr/bin/yofc-management-agent (new 66c9efbaea8d73e9' in ag and './usr/share/kura-management-agent/source-manifest.json (new b9081ec354a16598' in ag
src = log('agent-source-manifest-check.txt')
assert 'files in the manifest: 322' in src and 'byte-identical with the commit: 321' in src and "differing: 0 []" in src
assert "not in the commit: 1 ['Cargo.toml.staged']" in src and 'tracked source files of the commit not in the manifest: 0 []' in src
inputs = log('console-image-inputs-check.txt')
assert '228 commits ahead' in inputs and ' crates/console/tests/mtls.rs | 18 ++++' in inputs and '3b57dcc4b806edf951173107423a6d3dce4e5801' in inputs
m = json.load(open(os.path.join(ws, 'kura-management-console/docs/releases/v2026.12.0-yofc/manifest.json'), encoding='utf-8'))
net, agent = m['components']['networking'], m['components']['agent']
assert (net['tagObject'], net['revision'], net['repositoryHeadAtTagging']) == (NET_TAG, NET_REV, NET_REV)
assert (net['deb']['file'], net['deb']['sha256'], net['deb']['arch']) == ('networking-r386.deb', '6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68', 'all')
assert net['deb']['artifactSource'].endswith('firewall-refused-r386/artifacts/networking-r386.deb')
assert (agent['tagObject'], agent['revision'], agent['repositoryHeadAtTagging']) == (AG_TAG, AG_REV, AG_REV)
assert (agent['deb']['file'], agent['deb']['sha256'], agent['deb']['arch']) == ('kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb', '8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3', 'arm64')
assert agent['deb']['artifactSource'].endswith('eth-adoption-r335/artifacts-r335/agent-deb/kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb')
assert 'kura-management-agent' not in m['postReleaseCommitsNotInTag'] and m['postReleaseCommitsNotInTag']['kura-management-console']['commitsAhead'] == 228
mine = [a for a in m['amendments'] if a.get('kind') == 'tag-moved' and a['date'] == '2026-12-08' and a['previous']['tagObject'] in ('9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed', '0b8930cbcc3b62a735dbab358d4c55a38c51a77f')]
assert len(mine) == 2
last = {a['repository']: a for a in mine}          # R399 appended a sixth amendment (the Core); this checkpoint's two are found by their previous tag objects
assert last['kura-networking']['previous']['tagObject'] == '9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed' and last['kura-networking']['previous']['deb']['file'] == 'networking-r380.deb'
assert last['kura-management-agent']['previous']['tagObject'] == '0b8930cbcc3b62a735dbab358d4c55a38c51a77f' and last['kura-management-agent']['previous']['deb']['file'] == 'kura-management-agent_0.1.0~r289.017f799-1_arm64.deb'
assert all(a['kind'] == 'tag-moved' and a['date'] == '2026-12-08' for a in last.values()) and len(m['amendments']) >= 5
assert any(n.startswith('2026-12-08（第二次）') for n in m['notes']) and m['lastAmended'] == '2026-12-08'
assert m['components']['core']['revision'] == '1a23894fa9157b809fbe60a3d2e139d47ef68e6d' or any(a.get('repository') == 'kura' and a['previous']['revision'] == '1a23894fa9157b809fbe60a3d2e139d47ef68e6d' for a in m['amendments'])   # R399 moved the Core tag on
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R388: the release tags of kura-networking and kura-management-agent point at 3b40be2 and 23508ca on the fork (the '
      'upstream carries none); the other five tags are untouched; the manifest names the same objects and packages; the '
      'agent package was built from the tagged commit; 8/12')
