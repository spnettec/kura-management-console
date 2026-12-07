"""R371, read-only. The deployment-package lifecycle of R369 (install, instantiate, uninstall with the configuration
kept, delete) with a cold boot in each state: no firewall or NAT publication failed in any of the four starts."""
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
for name in ('fw-install-boot', 'fw-dp-present', 'fw-instances-without-dp', 'fw-nothing-left'):
    start, stop, failures, completions, rules = reading(name)
    assert start == end and stop > start and failures == '' and completions == 5 and rules == ('361', '24', '25'), (name, start, end, failures, rules)
    end = stop
mains(('installed-main', 'main-dp-present', 'main-instances-without-dp', 'main-nothing-left'), '44:14905389')
assert log('identity-anchor.log').split('active')[0].strip() == '44:14905389'
for name, lines in (('journal-install-boot', 447), ('journal-dp-present', 732), ('journal-instances-without-dp', 1017), ('journal-nothing-left', 1305)):
    text = log(name + '.log')
    assert text.count('\n') == lines and 'firewall publication refused' not in text and 'Firewall publication failed' not in text, name
dp = {name: log(name + '.log') for name in ('dp-install', 'dp-instantiate', 'dp-uninstall', 'dp-delete-instances')}
assert "packages: {'yofc-iot-apps-abplc': '0.0.1.20261203134722'}" in dp['dp-install'] and 'driver factory registered: True' in dp['dp-install']
assert 'both instances tracked: True' in dp['dp-instantiate'] and 'Activating AB-PLC Driver... Done' in dp['dp-instantiate']
assert 'driver factory registered: False' in dp['dp-uninstall'] and 'still holds the Driver configuration: True, the Asset configuration: True' in dp['dp-uninstall']
assert "instances tracked afterwards: {'r371-ab'}; snapshot holds the Driver: False, the Asset: False" in dp['dp-delete-instances']
removed('yofc-firewall-dp-boot-r371-20261207')
sums()
print('R371: with the DP installed, with its instances, with the instances left behind and with nothing left, the '
      'four cold boots of the release set each completed all five firewall and NAT publications with the rules in '
      'effect; root device 44 throughout; the deployment package is not the cause of the R369 failure; 6/12')
