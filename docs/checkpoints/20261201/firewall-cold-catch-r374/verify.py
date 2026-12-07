"""R374, read-only. 23 cold boots of the release set; the boot whose root device number differs is the boot whose
site firewall restore and Kura firewall/NAT publications are refused; the publication history is complete and its
rootScope is the one computed with the usual root device number."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8', errors='replace').read()


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len(rows) == 79 and {rc for _, rc in rows} == {'0'}, len(rows)
assert [label for label, _ in rows][:4] == ['protected-before', 'create', 'stage', 'install']
assert log('hit.txt').strip() == 'failure seen at cold boot: 23'
table = []
for i in ['install-boot'] + ['cold-%d' % n for n in range(1, 24)]:
    main, fw = log('main-%s.log' % i), log('fw-%s.log' % i)
    table.append((i, re.search(r'^Root (\d+):(\d+)$', main, re.M).groups(), int(re.search(r'failures among the new kura\.log lines: (\d+)', fw).group(1)),
                  int(re.search(r'completions among the new kura\.log lines: (\d+)', fw).group(1)), re.search(r'nft lines (\d+); iptables filter lines (\d+)', fw).groups()))
    for needle in ('Java Main ', 'Recovery HTTPS 200', ':14914885'):
        assert needle in main, (i, needle)
for i, (dev, inode), failures, completions, rules in table:
    assert inode == '14914885'
    if i == 'cold-23':
        assert (dev, failures, completions, rules) == ('49', 12, 5, ('0', '3')), (i, dev, failures, rules)
    elif i == 'install-boot':                   # read 25 s after the service came up, before the installation boot's last publications
        assert (dev, failures, rules) == ('44', 0, ('238', '13')), (i, dev, failures, rules)
    else:
        assert (dev, failures, completions, rules) == ('44', 0, 6 if i == 'cold-1' else 5, ('361', '24')), (i, dev, failures, rules)   # cold-1 also counts the installation boot's last publication
assert 'failures=12' not in log('caught-summary.txt') and '| cold-23 | Root 49:14914885 | 12 | 5 | nft lines 0; iptables filter lines 3; nat lines 4 |' in log('caught-summary.txt')
fw = log('fw-cold-23.log')
for needle in ('--- publication failures among the new kura.log lines: 12', '--- effective rules: nft lines 0; iptables filter lines 3; nat lines 4'):
    assert needle in fw, needle
assert '--- worker journal lines (unit kura-firewall-publish@*.service, whole journal): 1\n-- No entries --' in fw   # fw.sh's per-unit filter never matched; the worker's lines are read from the whole journal below
assert int(re.search(r'journal positive control: (\d+) probe line', fw).group(1)) >= 1      # one probe line per reading, cumulative
journal = log('journal-cold-23.log')
assert journal.count('Firewall publication failed: UNPAIRED: original firewall request') == 6
assert journal.count('Kura firewall publication refused: NO_FIREWALL_RESULT') == 6
assert journal.count('Cannot restore site firewall rules: Original firewall publication is pending') == 1
assert re.search(r'r374-probe\[\d+\]: journal probe', journal)
assert all(label != 'park' for label, _ in rows)                       # the round stopped at the failure; the container was kept
klog = log('kura-cold-23.log')
for needle, count in (('Incomplete firewall publication response', 5), ('Failed to apply firewall configuration', 2), ('Failed to set Firewall Flooding Protection', 3),
                      ('Failed to apply network configuration', 1), ('Failed to replace all NAT rules with new ones for interfaces: []', 1)):
    assert klog.count(needle) == count, (needle, klog.count(needle))
assert log('fw-cold-22.log').count('--- publication failures among the new kura.log lines: 0') == 1     # the life before ran with device 44 and was fine
history = os.path.join(ev, 'caught', 'var', 'lib', 'kura-legacy-firewall', 'publication')
names = os.listdir(history)
intents = {n.split('.')[0] for n in names if n.endswith('.intent')}
results = {n.split('.')[0] for n in names if n.endswith('.result')}
assert intents == results and len(intents) == 178 and not [n for n in names if n.endswith('.staged')]
scopes = {json.load(open(os.path.join(history, n), 'rb'))['rootScope'] for n in names if n.endswith('.intent')}
assert scopes == {'2c8f0e07aa2ecd40365028fcf9505fa1373baa32286e04360f083acd95fa4a86'}
assert not os.path.exists(os.path.join(ev, 'caught', 'var', 'lib', 'kura-legacy-firewall', 'rules', 'publication-sender', 'pending'))
analysis = log('caught-scope-analysis.txt')
assert 'root now: device 49 inode 14914885 | publication directory: device 49 inode 14916300' in analysis
assert 'eeb70d382eebd3fe78947f2658efcd0febbe89747da26edb0b72fc48ee2f4e94' in analysis and '2c8f0e07aa2ecd40365028fcf9505fa1373baa32286e04360f083acd95fa4a86' in analysis
removed = log('container-removed.log')
for needle in ('removed container yofc-firewall-cold-catch-r374-20261207', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in removed, needle
assert 'exited exit=0 label=r374-firewall-cold-catch mounts=[]' in log('park-after-catch.log')
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R374: of 23 cold boots the 22 with root device 44 published the firewall and NAT (nft 361 lines); the one with '
      'root device 49 was refused by the boot script and by the worker and ran with no Kura rules; the publication '
      'history is complete and its rootScope is the value computed with device 44; 6/12')
