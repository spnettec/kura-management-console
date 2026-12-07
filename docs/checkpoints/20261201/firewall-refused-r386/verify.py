"""R386, read-only: on the release set (Core at the moved tag 1a23894) with the Networking package of 3b40be2, a boot
whose site rules could not be restored is left open - the kernel keeps its defaults, the LAN services and the recovery
endpoint answer - and the refusal is recorded and reported; complete-restore / abandon-restore still end a pending
restore; a history of another Root scope is left open with the refusal recorded and its packages refused until the
Root pairs again."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()
codes = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l and not l.startswith('build-networking'))
assert len(codes) == 66 and all(c == '0' for c in codes.values()), codes
builds = dict(l.split('\t') for l in log('exit-codes.tsv').splitlines() if l.startswith('build-networking'))
assert builds == {'build-networking': '0', 'build-networking-387': '0'}, builds          # the package and its same-source successor
text = log('install.log')
for needle in ('PACKAGE-SET fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535', ' 6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68',
              'kura-core installed 6.0.0+api2~git20261207121054.1a23894-1', 'kura-networking installed 3.0.0~git20261207212819.3b40be2-386'):
    assert needle in text, needle
assert open(os.path.join(here, 'build', 'formal-tests-summary.tsv')).read().splitlines()[-1] == 'TOTAL\t2299\t0\t0\t0'
assert open(os.path.join(here, 'build', 'deb-sha256s.txt')).read().split()[0] == '6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68'

def open_rules(name, nft, jumps=21):
    t = log('state-%s.log' % name)
    assert re.search(r'^--- refused.json:\nnone$', t, re.M), name
    assert 'nft %d lines' % nft in t and 'jumps to kura chains %d' % jumps in t, name
def refused(name, reason):
    t = log('state-%s.log' % name)
    assert 'iptables filter 3 lines (jumps to kura chains 0); ip6tables filter 3 lines; nat 4 lines; nft 0 lines' in t, name
    assert t.count('-P INPUT ACCEPT') == 3 and t.count('-P FORWARD ACCEPT') == 3 and t.count('-P OUTPUT ACCEPT') == 3 and 'DROP' not in t, name     # both families and the policies line
    record = json.loads(re.search(r'^--- refused.json:\n(\{.*\})$', t, re.M).group(1))
    assert record['reason'] == reason and record['schema'] == 1 and record['profile'] == 'networking' and len(record['root']) == 2, (name, record)
    return record
def channel(name, dropped):
    t = log('channel-%s.log' % name)
    for port in (22, 443, 9443):
        if port in dropped:
            assert 'peer -> gateway tcp/%d: exit 124 after 6 s' % port in t, (name, port)
        else:
            assert re.search(r'peer -> gateway tcp/%d: exit 0 after \d+ s' % port, t), (name, port)
    assert '2 packets transmitted, 2 received, 0% packet loss' in t.split('unsolicited')[0], name
    assert 'KURA RESTARTED' not in t and 'kura did not restart' in t, name
def status(name, refused_restore, pending_restore, pending_publication=False):
    path = 'disp-status-%s.log' % name
    text = log(path) if os.path.exists(os.path.join(ev, path)) else log('state-%s.log' % name)     # the installation boot's status is in its state reading
    j = json.loads(re.search(r'^(\{.*\})$', text, re.M).group(1))
    assert j['pendingPublication'] is pending_publication and bool(j['pendingRestore']) is pending_restore and bool(j['refusedRestore']) is refused_restore, (name, j)
    return j
def putfw(name, applied):
    line = 'RESULT %s %s' % (name, 'APPLIED' if applied else 'NOT-APPLIED')
    assert line in log('putfw-%s.log' % name), (name, line)

open_rules('install-boot', 361); channel('install-boot', (9443,)); status('install-boot', False, False); putfw('baseline', True)
record = refused('refused-a', 'Pending firewall restore belongs to different inputs, Root, boot or namespace')
assert record['boot'] == json.loads(re.search(r'^(\{.*\})$', log('disp-status-refused-a.log'), re.M).group(1))['boot']
channel('refused-a', ()); status('refused-a', True, True); putfw('refused-a', False)
assert 'Recovery HTTPS 200' in log('main-refused-a.log') and 'Recovery HTTPS 200' in log('installed-main.log')
j = json.loads(re.search(r'^(\{.*\})$', log('disp-complete-restore.log'), re.M).group(1))
assert log('disp-complete-restore.log').startswith('disposition complete-restore -> exit 0') and j['restore'] == '0 0' and j['refusedRestore']['reason'].startswith('Pending firewall restore')
open_rules('after-complete', 362, 22);       # the open-port row of the PUTs is a rule of its own here channel('after-complete', (9443,)); putfw('after-complete', True); status('after-complete', False, False)
needles = ('Permission denied\nexit 126', 'Invalid firewall disposition\nexit 1', 'No pending boot restore to dispose of\nexit 1', 'refused.json: none; pending.json: none')
for needle in needles:
    assert needle in log('disp-negative.log'), needle
refused('refused-a2', 'Pending firewall restore belongs to different inputs, Root, boot or namespace'); channel('refused-a2', ())
assert log('disp-abandon-restore.log').startswith('disposition abandon-restore -> exit 0') and 'restore' not in json.loads(re.search(r'^(\{.*\})$', log('disp-abandon-restore.log'), re.M).group(1))
refused('after-abandon', 'Pending firewall restore belongs to different inputs, Root, boot or namespace'); channel('after-abandon', ())
open_rules('restored-by-boot', 361); status('restored-by-boot', False, False)
refused('refused-b', 'Original firewall publication is pending'); channel('refused-b', ())
b = json.loads(re.search(r'^exit 0\n(\{.*\})$', log('state-refused-b.log'), re.M).group(1))
assert b['pendingPublication'] is True and b['pendingRestore'] is None and b['refusedRestore']['reason'] == 'Original firewall publication is pending'
assert 'Cannot maintain Networking packages: Original firewall publication is pending' in log('netup-refused.log') and 'dpkg -i exit 1' in log('netup-refused.log')
refused('refused-b2', 'Original firewall publication is pending')
assert '40 records' in log('scope-restored.log')
open_rules('paired-again', 361); status('paired-again', False, False); putfw('paired-again', True)
assert 'dpkg -i exit 0' in log('netup-apply.log') and '3.0.0~git20261207213118.3b40be2-387' in log('netup-apply.log')
open_rules('after-netup', 361)
for n in (1, 2, 3):
    open_rules('final-%d' % n, 361); status('final-%d' % n, False, False)
    fw = log('fw-final-%d.log' % n)
    assert 'publication completions among the new kura.log lines: 5' in fw and re.search(r'publication failures among the new kura\.log lines:\n(.*?)--- publication completions', fw, re.S).group(1).strip() == '', n
journal = log(os.path.join('guest', 'journal.txt'))
assert len(re.findall(r'Cannot restore site firewall rules', journal)) == 4 and len(re.findall(r'left open', journal)) == 4 and 'Closed fallback' not in journal
assert not re.search(r'oom|Out of memory|Killed', journal)
assert len(re.findall(r'Kura has net admin', log('kura.log'))) == 11
ids = {log('kura-id-%s.log' % k).strip() for k in ('install-boot', 'after-channel', 'after-putfw')}
assert len(ids) == 1 and 'NRestarts=0' in next(iter(ids)), ids
for needle in ('removed container yofc-firewall-refused-r386-20261208', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('container-removed.log'), needle
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R386: a boot whose site rules could not be restored is left open (kernel defaults; LAN services, 443 and 9443 '
      'answer) with the refusal recorded and reported; complete-restore and abandon-restore still end a pending restore; '
      'a history of another Root scope stays open and recorded with its packages refused until the Root pairs again; 8/12')
