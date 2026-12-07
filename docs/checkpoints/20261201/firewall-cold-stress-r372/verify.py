"""R372, read-only. Eight cold boots of the release set: the fifth, the one whose root device number is 54 instead
of 44, was refused by the boot script and by the publication worker and ran without Kura rules; the other seven
and the installation boot published normally."""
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
assert len(rows) == 34 and {rc for _, rc in rows} == {'0'}
end = 0
for name in ['fw-install-boot'] + ['fw-cold-%d' % n for n in range(1, 9)]:
    start, stop, failures, completions, rules = reading(name)
    assert start == end and stop > start and completions == 5, (name, start, end)
    end = stop
    label = name.replace('fw-', '')
    main = log(('main-%s.log' % label) if label != 'install-boot' else 'main-install-boot.log')
    device = re.search(r'^Root (\d+):14909739$', main, re.M).group(1)
    if label == 'cold-5':
        assert (device, failures, rules) == ('54', '12', ('0', '3', '4')), (label, device, failures, rules)
    else:
        assert (device, failures, rules) == ('44', '0', ('361', '24', '25')), (label, device, failures, rules)
mains(['main-cold-%d' % n for n in (1, 2, 3, 4, 6, 7, 8)] + ['main-install-boot'], '44:14909739')
mains(['main-cold-5'], '54:14909739')                    # a legal Main all the same: the gateway runs, only its firewall is absent
journal = log('journal-cold-5.log')
assert journal.count('Cannot restore site firewall rules: Original firewall publication is pending') == 1
assert journal.count('Firewall publication failed: UNPAIRED: original firewall request') == 6 and journal.count('Kura firewall publication refused: NO_FIREWALL_RESULT') == 6
assert 'Original firewall publication is pending' not in log('journal-cold-4.log')                 # the cumulative journal first shows it after the fifth boot
assert log('journal-cold-8.log').count('Cannot restore site firewall rules') == 1                 # only the fifth boot, in the cumulative journal
control = log('journal-positive-control.log')
assert 'r372-probe2' in control and 'StandardError=journal' in control and 'Address already in use' in control
removed('yofc-firewall-cold-stress-r372-20261207')
sums()
print('R372: eight cold boots of the release set; the fifth (root device 54) was refused by the boot script and by '
      'the worker and ran with no Kura rules, the other seven (root device 44) published normally; 6/12')
