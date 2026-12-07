"""R387, read-only: on the release set (Core 1a23894) with Networking from 3b40be2 (R386) and the Agent from the branch
head 23508ca (the R335 package 0.1.0~r335.23508ca-1, which recognises the firewall-ordered Core Networking drop-in in its
removal allowance), the fresh installation and a cold boot PASS; kura-networking is purged with plain dpkg while Kura is
stopped; after a cold boot without it the Agent starts through the removal-allowance path (active, NRestarts=0, the
Root's removal proof present), Kura runs without Networking, and the Agent keeps running across a second cold boot; after
the package is installed again the final cold boot publishes the firewall. The R238/R382 gap is closed on this build."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()
codes = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l)
assert len(codes) == 32 and codes['purge-networking'] == '1', codes
assert all(c == '0' for k, c in codes.items() if k != 'purge-networking'), codes
assert 'cd: /srv/yofc-r376: No such file or directory' in log('purge-networking.log') and 'dpkg' not in log('purge-networking.log')
text = log('install.log')
for needle in ('PACKAGE-SET fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68',
              'kura-management-agent installed 0.1.0~r335.23508ca-1', 'kura-networking installed 3.0.0~git20261207212819.3b40be2-386',
              'kura-core installed 6.0.0+api2~git20261207121054.1a23894-1'):
    assert needle in text, needle
WANT = {'A': '0.1.0~r335.23508ca-1', 'C': '6.0.0+api2~git20261207121054.1a23894-1', 'D': '2.0.0+api2~git20261203142658.a893fa5-1',
        'G': '3.0.0+api2~git20261203075433.e03c807-1', 'W': '3.0.0+api2~git20261202191014.36b6aff-1'}
WANT['N'] = '3.0.0~git20261207212819.3b40be2-386'
for tag in ('install-boot', 'cold-1', 'final'):
    data = json.load(open(os.path.join(ev, 'guest', 'read-%s.json' % tag)))
    assert data['installed'] == 'ACNGDW' and data['audit'] == '' and data['kura_active'] == 'active' and data['agent_active'] == 'active', tag
    assert data['versions'] == WANT and all(not states for states in data['sibling_bundles_not_active'].values()), (tag, data['versions'])
    assert data['sibling_bundle_count'] == {'D': 4, 'G': 2, 'N': 10, 'W': 13} and data['bundles'] == 244, tag
    assert all(v == 200 or (k == 'G' and v == 302) for k, v in data['probes'].items()), tag
    assert data['nft_lines'] == 361 and data['iptables_lines'] == 24 and data['root'] == 'Root 44:15759803', tag
    assert data['kura_log']['failed_apply_firewall'] == 0 and data['kura_log']['failed_nat'] == 0 and data['kura_log']['incomplete_firewall_response'] == 0, tag
    assert re.search(r'^VERDICT PASS$', log('read-%s.log' % tag), re.M), tag
    assert data['agent_unit'] == ['success', '0', 'active', 'running'], tag
    fw = log('fw-%s.log' % tag)
    assert 'publication completions among the new kura.log lines: 5' in fw and 'nft lines 361' in fw, tag
    state = log('state-%s.log' % tag)
    assert '"pendingPublication": false' in state and '"pendingRestore": null' in state, tag
    assert 'Recovery HTTPS 200' in log('installed-main.log' if tag == 'install-boot' else 'main-%s.log' % tag), tag
    agent = log('agent-%s.log' % tag)
    assert 'Result=success NRestarts=0 ExecMainStatus=0 ActiveState=active SubState=running' in agent, tag
    assert 'networking drop-in: present; removal proof: absent' in agent and 'agent local control socket: present' in agent, tag
undefined = json.loads(re.search(r'^R379 undefined (\{.*\})$', log('verify-undefined.log'), re.M).group(1))
assert undefined['untracked']['status'] == 404 and 'No configuration definition for pid no.such.pid' in undefined['untracked']['body']
assert undefined['batch']['h2_before'] == undefined['batch']['h2_after']
assert re.match(r'44:\d+', log('identity-anchor.log')) and log('guest-root-device').strip() == '44'
# the purge: plain dpkg, Kura stopped before it, nothing else touched
purge = log('purge-networking-2.log')
assert 'dpkg --purge kura-networking exit 0; kura-networking not-installed' in purge and 'purged; audit empty' in purge
assert 'Removing kura-networking (3.0.0~git20261207212819.3b40be2-386)' in purge
# without Networking: two cold boots, the Agent starts through the removal allowance and keeps running
without = json.load(open(os.path.join(ev, 'guest', 'read-without-networking.json')))
assert without['installed'] == 'ACGDW' and without['audit'] == '' and without['kura_active'] == 'active' and without['agent_active'] == 'active'
assert without['versions'] == {k: v for k, v in WANT.items() if k != 'N'} and without['probes'] == {'D': 200, 'G': 302, 'N': 404, 'W': 200}
assert without['sibling_dirs'] == ['deployment', 'management-ui', 'wires'] and without['sibling_bundle_count'] == {'D': 4, 'G': 2, 'W': 13}
assert without['nft_lines'] == 0 and without['iptables_lines'] == 3 and without['root'] == 'Root 44:15759803'
assert without['agent_unit'] == ['success', '0', 'active', 'running'] and re.search(r'^VERDICT PASS$', log('read-without-networking.log'), re.M)
enters = []
for name in ('agent-without-networking-1', 'agent-without-networking-2', 'agent-without-networking-3', 'agent-paired-again'):
    agent = log(name + '.log')
    assert 'kura active agent active' in agent and 'Result=success NRestarts=0 ExecMainStatus=0 ActiveState=active SubState=running' in agent, name
    assert 'kura-networking not-installed' in agent and 'networking drop-in: absent; removal proof: present' in agent, name
    assert 'agent local control socket: present' in agent and 'Root 44:15759803' in agent, name
    enters.append(re.search(r'ActiveEnterTimestamp=(.*)$', agent, re.M).group(1))
assert enters[0] == enters[1] and enters[0] != enters[2] == enters[3], enters          # 30 s later the same start; a new start after the second cold boot
main = log('main-without-networking-1.log')
assert main.count('active\n') == 4 and 'Recovery HTTPS 200' in main and 'NoNewPrivs:\t1' in main and 'CapEff:\t0000000000000400' in main
reinstall = log('reinstall-networking.log')
assert 'dpkg -i networking.deb exit 0; kura-networking installed 3.0.0~git20261207212819.3b40be2-386' in reinstall and 'kura started' in reinstall
assert 'networking drop-in: present; removal proof: absent' in log('agent-final.log')
journal = log(os.path.join('guest', 'journal.txt'))
assert journal.count('agent local control ready') == 5, journal.count('agent local control ready')
agent_lines = [l for l in journal.splitlines() if 'yofc-management-agent[' in l]
assert not any(' ERROR ' in l for l in agent_lines) and 'os error 2' not in journal
assert sum('WARN' in l for l in agent_lines) == 2 and all('local control peer rejected error=unexpected end of file' in l for l in agent_lines if 'WARN' in l)
assert len(re.findall(r'Unable to apply configuration to the device lo', log('kura.log'))) == 3
for needle in ('removed container yofc-agent-head-r387-20261208', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('container-removed.log'), needle
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R387: with the Agent from 23508ca the release set installs fresh and cold-boots; after kura-networking is purged '
      'with plain dpkg the Agent starts on the next two boots without it through the removal allowance (active, no '
      'restarts, the Root proof present) while Kura runs without Networking; after the reinstall the final cold boot '
      'publishes the firewall; the R238/R382 gap is closed on this build; 8/12')
