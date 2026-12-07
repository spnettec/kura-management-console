"""R384, read-only: the release set as the tag would point to it after a move - Core from kura 1a23894 (R379) and
Networking from kura-networking 5f8d68f (R380), the other four packages as in the tag - installed on a fresh container
with the installer's steps; readings after the installation boot and after a cold boot PASS with the firewall published;
the two new behaviours are in place (an update for a pid without a definition is refused with 404 and nothing applied;
the first GET after a PUT already carries the submitted rules; the disposition entry point answers)."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()
codes = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l)
assert codes and all(c == '0' for c in codes.values()), codes
needles = ('PACKAGE-SET fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535', ' b0dbb2d85ae2f36739ca0f393c5eb92d7c61a1e2137ef6d49cf4bb28bede31b3',
           'kura-core installed 6.0.0+api2~git20261207121054.1a23894-1', 'kura-networking installed 3.0.0~git20261207142943.5f8d68f-380',
           'kura-management-agent installed 0.1.0~r289.017f799-1', 'kura-management-ui installed 3.0.0+api2~git20261203075433.e03c807-1',
           'kura-deployment installed 2.0.0+api2~git20261203142658.a893fa5-1', 'kura-wires installed 3.0.0+api2~git20261202191014.36b6aff-1')
text = log('install.log')
for needle in needles:
    assert needle in text, needle
WANT = {'A': '0.1.0~r289.017f799-1', 'C': '6.0.0+api2~git20261207121054.1a23894-1', 'N': '3.0.0~git20261207142943.5f8d68f-380', 'G': '3.0.0+api2~git20261203075433.e03c807-1',
        'D': '2.0.0+api2~git20261203142658.a893fa5-1', 'W': '3.0.0+api2~git20261202191014.36b6aff-1'}
for tag in ('install-boot', 'cold-1'):
    data = json.load(open(os.path.join(ev, 'guest', 'read-%s.json' % tag)))
    assert data['installed'] == 'ACNGDW' and data['audit'] == '' and data['kura_active'] == 'active' and data['agent_active'] == 'active', tag
    assert data['versions'] == WANT and all(not states for states in data['sibling_bundles_not_active'].values()), (tag, data['versions'])
    assert all(v == 200 or (k == 'G' and v == 302) for k, v in data['probes'].items()), tag
    assert re.search(r'^VERDICT PASS$', log('read-%s.log' % tag), re.M), tag
    fw = log('fw-%s.log' % tag)
    assert 'publication completions among the new kura.log lines: 5' in fw and 'nft lines 361' in fw and 'iptables filter lines 24' in fw, tag
    state = log('state-%s.log' % tag)
    assert '--- closed-fallback.json:\nnone' in state and '"pendingPublication": false' in state and '"pendingRestore": null' in state and '"closedFallback": null' in state, tag
    assert 'exit 0' in state and 'nft 361 lines' in state, tag
    assert 'Recovery HTTPS 200' in log('installed-main.log' if tag == 'install-boot' else 'main-%s.log' % tag), tag
undefined = json.loads(re.search(r'^R379 undefined (\{.*\})$', log('verify-undefined.log'), re.M).group(1))
assert undefined['untracked']['status'] == 404 and 'No configuration definition for pid no.such.pid' in undefined['untracked']['body'] and undefined['batch']['h2_before'] == undefined['batch']['h2_after']
window = json.loads(re.search(r'^R379 window-b (\{.*\})$', log('verify-window.log'), re.M).group(1))
assert window['first_get_has_new_port'] is True and window['first_get_after_seconds'] < 0.5 and window['kernel_after']['5353'] == '1'
assert re.match(r'44:\d+', log('identity-anchor.log')), log('identity-anchor.log')
journal = log(os.path.join('guest', 'journal.txt'))
assert 'Cannot restore site firewall rules' not in journal and 'Closed fallback' not in journal
assert 'Kura has net admin' in log('kura.log') and len(re.findall(r'Kura has net admin', log('kura.log'))) == 2
needles2 = ('removed container yofc-release-set-r384-20261208', 'orbstack VMs identical', 'parallels VMs identical')
for needle in needles2:
    assert needle in log('container-removed.log'), needle
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R384: the release set with Core 1a23894 and Networking 5f8d68f installs fresh and passes its readings after the '
      'installation boot and a cold boot with the firewall published; an update for a pid without a definition is refused '
      '(404, nothing applied), the first GET after a PUT carries the new rules, the disposition entry point answers; 8/12')
