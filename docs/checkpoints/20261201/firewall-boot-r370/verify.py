"""R370, read-only. Six starts of the release set (installation boot, four cold boots, one Kura restart): every
firewall and NAT publication completed and the rules were in effect; the root device number stayed the same."""
import hashlib
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')


def log(name):
    return open(os.path.join(ev, name), encoding='utf-8', errors='replace').read()


def reading(name):
    text = log(name + '.log')
    start, end = map(int, re.search(r'kura\.log lines (\d+) -> (\d+)', text).groups())
    rest = text.split('--- publication failures among the new kura.log lines:', 1)[1]
    first = rest.split('\n', 1)[0].strip()          # R372 prints the count here; R370 and R371 print nothing
    body = rest.split('\n', 1)[1] if '\n' in rest else ''
    failures = (first if first.isdigit() else '') + body.split('--- publication completions', 1)[0].strip()
    return start, end, failures, int(re.search(r'completions among the new kura\.log lines: (\d+)', text).group(1)), re.search(r'nft lines (\d+); iptables filter lines (\d+); nat lines (\d+)', text).groups()


def sums():
    for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
        digest, rel = line.split('  ', 1)
        assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel


def removed(name):
    text = log('container-removed.log')
    for needle in ('removed container ' + name, 'orbstack VMs identical', 'parallels VMs identical'):
        assert needle in text, needle


def mains(labels, root):
    for label in labels:
        text = log(label + '.log')
        for needle in ('Root ' + root, 'Java Main ', 'Recovery HTTPS 200'):
            assert needle in text, (label, needle)

rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len(rows) == 19 and {rc for _, rc in rows} == {'0'}
end = 0
for name in ('fw-boot-0', 'fw-cold-1', 'fw-cold-2', 'fw-cold-3', 'fw-cold-4', 'fw-after-restart'):
    start, stop, failures, completions, rules = reading(name)
    assert start == end and stop > start and failures == '' and completions == 5 and rules == ('361', '24', '25'), (name, start, end, failures, rules)
    end = stop
mains(('installed-main', 'main-cold-1', 'main-cold-2', 'main-cold-3', 'main-cold-4', 'main-after-restart'), '44:14901634')
assert log('identity-anchor.log').split('active')[0].strip() == '44:14901634'
klog = log(os.path.join('guest', 'var', 'log', 'kura.log'))
assert klog.count('\n') == end == 2509
assert klog.count('Incomplete firewall publication response') == 0 and klog.count('Failed to replace all NAT') == 0
assert klog.count('Update NetworkConfigurationService... Done') == 6 and klog.count('Activating FirewallConfigurationService... Done') == 12
removed('yofc-firewall-boot-r370-20261207')
sums()
print('R370: installation boot, four cold boots and a Kura restart of the release set each completed all five '
      'firewall and NAT publications with the rules in effect (nft 361 lines); root device 44 throughout; 6/12')
