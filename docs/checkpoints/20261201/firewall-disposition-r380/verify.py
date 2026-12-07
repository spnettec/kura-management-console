"""R380, read-only: on the release set with the Networking package of kura-networking 5f8d68f, a refused boot restore
leaves a closed gateway that still serves loopback, its own connections' replies, ICMP and SSH; Root's
complete-restore / abandon-restore end a pending restore; a history of another Root scope has no disposition and
keeps the gateway closed (packages refused) until a boot pairs its Root again; the three superseded designs are on
record with their failure."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')


def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()


def needles(name, *needles):
    text = log(name)
    for needle in needles:
        assert needle in text, (name, needle)


def json_line(name):
    return json.loads(re.search(r'^(\{.*\})$', log(name), re.M).group(1))


def kernel(name):
    return re.search(r'^--- kernel: (.*)$', log('state-%s.log' % name), re.M).group(1)


def closed(name, reason):
    text = log('state-%s.log' % name)
    record = json.loads(re.search(r'^--- closed-fallback.json:\n(\{.*\})$', text, re.M).group(1))
    assert record['reason'] == reason and record['schema'] == 1, (name, record['reason'])
    assert {family: len(rules) for family, rules in record['applied'].items()} == {'iptables': 5, 'ip6tables': 6}, name
    for family in ('iptables', 'ip6tables'):
        for rule in record['applied'][family]:
            assert rule[-2:] == ['-j', 'ACCEPT'], rule                 # a rule without a target only counts
    for rule in ('-P INPUT DROP', '-P FORWARD DROP', '-P OUTPUT ACCEPT', '-A INPUT -i lo -j ACCEPT',
                 '-A INPUT -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT', '-A INPUT -p icmp -j ACCEPT',
                 '-A INPUT -p udp -m udp --dport 68 -j ACCEPT', '-A INPUT -p tcp -m tcp --dport 22 -j ACCEPT'):
        assert rule in text, (name, rule)
    assert '-A INPUT -p ipv6-icmp -j ACCEPT' in text and '-kura' not in text.replace('jumps to kura chains 0', ''), name
    assert 'nft 29 lines' in kernel(name) and 'iptables filter 8 lines' in kernel(name), name


def open_rules(name, nft, jumps=21):
    text = log('state-%s.log' % name)
    assert re.search(r'^--- closed-fallback.json:\nnone$', text, re.M), name
    assert 'nft %d lines' % nft in kernel(name) and 'jumps to kura chains %d' % jumps in kernel(name), name
    assert 'publication-history: none' in text, name


def channel(name, reached, dropped):
    text = log('channel-%s.log' % name)
    for port in reached:
        assert re.search(r'peer -> gateway tcp/%d: exit (0|1) after \d+ s' % port, text), (name, port)
    for port in dropped:
        assert 'peer -> gateway tcp/%d: exit 124 after 6 s' % port in text, (name, port)
    assert '2 packets transmitted, 2 received, 0% packet loss' in text, (name, 'outbound')
    assert 'KURA RESTARTED' not in text and 'kura did not restart' in text, name


def status(name, pending_publication, pending_restore, fallback):
    record = json_line('disp-status-%s.log' % name)
    assert record['pendingPublication'] is pending_publication, (name, record['pendingPublication'])
    assert bool(record['pendingRestore']) is pending_restore, name
    assert bool(record['closedFallback']) is fallback, name


def putfw(name, applied):
    assert ('RESULT %s APPLIED' % name) in log('putfw-%s.log' % name) if applied else ('RESULT %s NOT-APPLIED' % name) in log('putfw-%s.log' % name), name
    assert 'absent from configuration' not in log('putfw-%s.log' % name), name      # the wrong report is gone (5f8d68f)


codes = dict(line.split('\t') for line in log('exit-codes.tsv').splitlines() if line and not line.startswith('build-networking'))
assert codes and all(code == '0' for code in codes.values()), codes
needles('install.log', 'PACKAGE-SET afbe0446562a398f52bc28ca8955083a9123655ae8949a3122d8de052248e6d2',
        ' b0dbb2d85ae2f36739ca0f393c5eb92d7c61a1e2137ef6d49cf4bb28bede31b3', 'kura-networking installed 3.0.0~git20261207142943.5f8d68f-380',
        'kura-core installed 6.0.0+api2~git20261207045339.9b62139-1')
assert log('deb-sha256s.txt').split()[0] == 'b0dbb2d85ae2f36739ca0f393c5eb92d7c61a1e2137ef6d49cf4bb28bede31b3'
assert log('formal-tests-summary.tsv').splitlines()[-1] == 'TOTAL\t2299\t0\t0\t0'
# the installation boot
needles('installed-main.log', 'Recovery HTTPS 200'); needles('main-closed-a.log', 'Recovery HTTPS 200')
open_rules('install-boot', 361); channel('install-boot', (22, 443), (9443,)); putfw('baseline', True)
ids = {name: log('kura-id-%s.log' % name).strip() for name in ('install-boot', 'after-channel', 'after-putfw')}
assert len(set(ids.values())) == 1 and 'NRestarts=0' in ids['install-boot'], ids          # neither the link nor the PUT restarted Kura
# (a) a restore record of another boot: closed, managed, refused for Kura, then complete-restore
closed('closed-a', 'Pending firewall restore belongs to different inputs, Root, boot or namespace')
channel('closed-a', (22,), (443, 9443)); status('closed-a', False, True, True); putfw('closed-a', False)
complete = json_line('disp-complete-restore.log')
assert log('disp-complete-restore.log').startswith('disposition complete-restore -> exit 0') and complete['restore'] == '0 0'
assert complete['receipt'].startswith('boot-restore/dispositions/') and complete['closedFallback']['reason'].startswith('Pending firewall restore')
open_rules('after-complete', 373, 22)     # the two open-port rows of the PUTs are rules of their own here; channel('after-complete', (22, 443), (9443,)); putfw('after-complete', True)
status('after-complete', False, False, False)
needles('disp-negative.log', 'Permission denied\nexit 126', 'Invalid firewall disposition\nexit 1',
        'No pending boot restore to dispose of\nexit 1', 'closed-fallback.json: none; pending.json: none')
# (a2) abandon-restore: closed until the next boot
closed('closed-a2', 'Pending firewall restore belongs to different inputs, Root, boot or namespace'); channel('closed-a2', (22,), (443, 9443))
assert log('disp-abandon-restore.log').startswith('disposition abandon-restore -> exit 0') and 'restore' not in json_line('disp-abandon-restore.log')
closed('after-abandon', 'Pending firewall restore belongs to different inputs, Root, boot or namespace'); channel('after-abandon', (22,), (443, 9443))
open_rules('restored-by-boot', 361); status('restored-by-boot', False, False, False); needles('main-restored-by-boot.log', 'Recovery HTTPS 200')
# (b) a history of another Root scope: closed while it differs, packages refused, nothing to adopt, recovered when it pairs again
needles('foreign-scope.log', 'every record copied byte for byte')
closed('closed-b', 'Original firewall publication is pending'); channel('closed-b', (22,), (443, 9443))
record = json.loads(re.search(r'^exit 0\n(\{.*\})$', log('state-closed-b.log'), re.M).group(1))
assert record['pendingPublication'] is True and record['pendingRestore'] is None and record['closedFallback']['reason'] == 'Original firewall publication is pending'
needles('netup-refused.log', 'Cannot maintain Networking packages: Original firewall publication is pending', 'dpkg -i exit 1',
        'kura-networking installed 3.0.0~git20261207142943.5f8d68f-380')
closed('closed-b2', 'Original firewall publication is pending')
needles('scope-restored.log', '40 records, inode 15394824')
open_rules('paired-again', 361); status('paired-again', False, False, False); putfw('paired-again', True)
needles('netup-apply.log', 'dpkg -i exit 0', 'kura-networking installed 3.0.0~git20261207143053.5f8d68f-381', 'audit: []', 'kura active agent active')
open_rules('after-netup', 361); needles('main-after-netup.log', 'Recovery HTTPS 200'); needles('main-paired-again.log', 'Recovery HTTPS 200')
# (c) the next three boots publish by themselves
for n in (1, 2, 3):
    open_rules('final-%d' % n, 361); status('final-%d' % n, False, False, False)
    text = log('fw-final-%d.log' % n)
    failures = re.search(r'--- publication failures among the new kura\.log lines:\n(.*?)--- publication completions', text, re.S).group(1)
    assert not [line for line in failures.splitlines() if line.strip()] and 'publication completions among the new kura.log lines: 5' in text, n
needles('main-final.log', 'Recovery HTTPS 200')
journal = log(os.path.join('guest', 'journal.txt'))
assert 'Closed fallback rules applied until the site rules can be restored again' in journal and 'Cannot restore site firewall rules' in journal
assert not re.search(r'oom|Out of memory|Killed', journal)
assert len(re.findall(r'Kura has net admin', log('kura.log'))) == 11          # every start is one the driver asked for
needles('container-removed.log', 'removed container yofc-firewall-disposition-r380-20261207', 'orbstack VMs identical', 'parallels VMs identical')
# the superseded designs, as recorded
attempt1 = log(os.path.join('scene-attempt-1', 'kernel-and-journal-of-the-closed-boot.txt'))
# the first build's loopback rule without a target: it counted the packets and the policy dropped them
assert re.search(r'iifname "lo" counter packets \d+ bytes \d+', attempt1) and 'policy drop;' in attempt1
assert re.search(r'Chain INPUT \(policy DROP \d+ packets, \d+ bytes\)', attempt1)
assert 'iifname "lo" counter packets 31 bytes 1836 (verdict continue)' in log(os.path.join('scene-attempt-1', 'README.txt'))
assert log(os.path.join('scene-attempt-1', 'exit-codes.tsv')).splitlines()[-1] == 'main-closed-a\t28'
needles(os.path.join('scene-attempt-2-adopt-receipt-refused-by-the-worker', 'disp-adopt-publication.log'), 'disposition adopt-publication -> exit 1',
        'UNPAIRED: unexpected firewall journal entry')
needles(os.path.join('scene-attempt-3-archive-breaks-the-worker', 'main-restored-by-boot.log'), 'curl: (28)')
assert 'CONFLICT: managed rule 1 missing or out of order' in log(os.path.join('scene-attempt-3-archive-breaks-the-worker', 'attempt-3-journal-kura-kernel.txt'))
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R380: on the release set with the Networking package of 5f8d68f a refused boot restore leaves a closed gateway '
      '(loopback, own replies, ICMP, DHCP client, SSH; Kura and the agent keep working); complete-restore and '
      'abandon-restore end a pending restore; a history of another Root scope keeps the gateway closed and packages '
      'refused until a boot pairs its Root again; three superseded designs recorded; 8/12')
