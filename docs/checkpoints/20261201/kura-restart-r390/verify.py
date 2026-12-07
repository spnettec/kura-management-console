"""R390, read-only: the Kura restart recorded as unexplained in R380's second attempt was the driver's own cold boot -
every new Equinox container of that log lines up with a driver-initiated cold boot or package-maintenance stop, and a
cold boot of the container leaves no "Framework stop" lines in this product (R387 and this round show the same). On the
release set the sequence was reproduced 24 times with both orders, after a cold boot in the second scene: Kura never
restarted (the invocation id never changed, NRestarts stayed 0), no OOM kill occurred - none under a synthetic memory
pressure probe either - and no JVM error file or heap dump appeared."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
def log(scene, name):
    return open(os.path.join(here, scene, 'evidence', name), encoding='utf-8').read()
def codes(scene):
    c = dict(l.split('\t') for l in log(scene, 'exit-codes.tsv').splitlines() if l)
    return c
# ---- first scene: 8 cycles, update -> wait -> link
c = codes('first-scene')
assert len(c) == 45 and c['identity-anchor'] == '2' and all(v == '0' for k, v in c.items() if k != 'identity-anchor'), c
assert 'unexpected EOF' in log('first-scene', 'identity-anchor.log')
text = log('first-scene', 'install.log')
for needle in ('kura-core installed 6.0.0+api2~git20261207121054.1a23894-1', 'kura-networking installed 3.0.0~git20261207212819.3b40be2-386',
              'kura-management-agent installed 0.1.0~r335.23508ca-1'):
    assert needle in text, needle
for tag in ('install-boot', 'final'):
    data = json.load(open(os.path.join(here, 'first-scene', 'evidence', 'guest', 'read-%s.json' % tag)))
    assert data['installed'] == 'ACNGDW' and data['audit'] == '' and data['kura_active'] == 'active' and data['agent_active'] == 'active', tag
    assert re.search(r'^VERDICT PASS$', log('first-scene', 'read-%s.log' % tag), re.M), tag
assert 'Recovery HTTPS 200' in log('first-scene', 'installed-main.log')
ids = [re.search(r'InvocationID=([0-9a-f]{32})', log('first-scene', n)).group(1) for n in sorted(os.listdir(os.path.join(here, 'first-scene', 'evidence'))) if re.match(r'kura-id-.*\.log$', n)]
assert len(ids) == 10 and len(set(ids)) == 1, ids
for n in ('kura-id-0.log', 'kura-id-final.log'):
    t = log('first-scene', n)
    assert 'Result=success NRestarts=0 ExecMainCode=0 ExecMainStatus=0' in t and 'oom_kill 0' in t and t.count('oom_kill 0') == 2 and 'memory.peak: 1173749760' in t, n
puts = [n for n in os.listdir(os.path.join(here, 'first-scene', 'evidence')) if re.match(r'putfw-c\d+-.*\.log$', n)]
assert len(puts) == 16
for n in puts:
    t = log('first-scene', n)
    assert re.search(r'PUT firewall\.open\.ports (add|remove) udp/539\d -> 200', t) and 'RESULT' in t and 'APPLIED' in t and 'NOT-APPLIED' not in t, n
veths = [n for n in os.listdir(os.path.join(here, 'first-scene', 'evidence')) if re.match(r'veth-c\d\.log$', n)]
assert len(veths) == 8
for n in veths:
    t = log('first-scene', n)
    assert 'kura did not restart' in t and 'KURA RESTARTED' not in t, n
    assert 'peer -> gateway tcp/22: exit 0' in t and 'peer -> gateway tcp/443: exit 0' in t and 'peer -> gateway tcp/9443: exit 124 after 6 s' in t, n
    assert 'pair left: 0' in t, n
for needle in ('removed container yofc-kura-restart-r390-20261208', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('first-scene', 'container-removed.log'), needle
# ---- second scene: a cold boot, then 16 cycles in both orders, then the memory-pressure probe
c = codes('second-scene')
assert len(c) == 103 and c['putfw'] == '127' and all(v == '0' for k, v in c.items() if k != 'putfw'), c
assert 'hog-remove: command not found' in log('second-scene', 'putfw.log')
for tag in ('install-boot', 'final', 'after-hog'):
    data = json.load(open(os.path.join(here, 'second-scene', 'evidence', 'guest', 'read-%s.json' % tag)))
    assert data['installed'] == 'ACNGDW' and data['audit'] == '' and data['kura_active'] == 'active' and data['agent_active'] == 'active', tag
    assert re.search(r'^VERDICT PASS$', log('second-scene', 'read-%s.log' % tag), re.M), tag
jvm = log('second-scene', 'jvm-args.log')
for needle in ('java -Xms256m -Xmx1024m -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=log/kura-heapdump.hprof -XX:ErrorFile=log/kura-error.log', 'MemoryMax=infinity'):
    assert needle in jvm, needle
after_cold = log('second-scene', 'kura-id-after-cold.log')
assert 'MainPID=839 ' in after_cold and 'InvocationID=07a06d0bd0d24d4188ff309aa0a2507e' in after_cold and 'NRestarts=0' in after_cold
assert 'memory.max 1992294400' in after_cold and 'Equinox container ids in kura.log: 2' in after_cold
names = sorted(os.listdir(os.path.join(here, 'second-scene', 'evidence')))
ids = [re.search(r'InvocationID=([0-9a-f]{32})', log('second-scene', n)).group(1) for n in names if re.match(r'kura-id-.*\.log$', n)]
assert len(ids) == 30 and set(ids) == {'07a06d0bd0d24d4188ff309aa0a2507e'}, (len(ids), set(ids))
for n in [n for n in names if re.match(r'kura-id-.*\.log$', n)]:
    t = log('second-scene', n)
    assert 'Result=success NRestarts=0 ExecMainCode=0 ExecMainStatus=0' in t and t.count('oom 0 oom_kill 0') == 2, n
    assert re.search(r'oom_kill \d+ oom_group_kill 0', t) and re.search(r'^container memory\.events: .* oom_kill 0 ', t, re.M), n
puts = [n for n in names if re.match(r'putfw-c\d+-.*\.log$', n)] + ['putfw-hog-add.log', 'putfw-hog-remove.log']
assert len(puts) == 34
for n in puts:
    t = log('second-scene', n)
    assert re.search(r'PUT firewall\.open\.ports (add|remove) udp/5[45]\d\d -> 200', t) and 'APPLIED' in t and 'NOT-APPLIED' not in t, n
veths = [n for n in names if re.match(r'veth-(c\d+|hog)\.log$', n)]
assert len(veths) == 9
for n in veths:
    t = log('second-scene', n)
    assert 'kura did not restart' in t and 'KURA RESTARTED' not in t and 'pair left: 0' in t, n
for kind, count in (('link-up', 8), ('link-down', 8)):
    ls = [n for n in names if re.match(r'%s-c\d+\.log$' % kind, n)]
    assert len(ls) == count, (kind, ls)
    for n in ls:
        t = log('second-scene', n); assert 'InvocationID=07a06d0bd0d24d4188ff309aa0a2507e' in t and ' NRestarts=0 ' in t, n
hog = log('second-scene', 'hog-started.log').split()
assert hog == ['active', 'inactive'], hog
probe = log('second-scene', 'kura-id-hog.log')
assert 'memory.current 1991643136 memory.peak 1992294400 memory.max 1992294400' in probe and 'max 165 oom 0 oom_kill 0' in probe
for n in ('kura-id-after-hog.log', 'kura-id-after-hog-2.log', 'kura-id-hog-removed.log'):
    assert 'max 338 oom 0 oom_kill 0' in log('second-scene', n) and 'hs_err or heap dump files: 0' in log('second-scene', n), n
files = log('second-scene', 'jvm-files.log')
assert '--- heap dumps or JVM error files anywhere under /opt/eclipse/kura:\n--- journal lines about the kura unit' in files, files
for needle in ('removed container yofc-kura-restart-r390b-20261208', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('second-scene', 'container-removed.log'), needle
# ---- what a cold boot looks like in kura.log, and the second attempt of R380 read again
starts = open(os.path.join(here, 'evidence-container-starts.txt'), encoding='utf-8').read()
sections = {}
current = None
for l in starts.split('\n'):
    if l.startswith('== '):
        current = l[3:]; sections[current] = []
    elif current is not None and 'container' in l:
        sections[current].append(l)
assert len(sections) == 4, list(sections)
key380 = [k for k in sections if 'scene-attempt-2' in k][0]; key387 = [k for k in sections if 'agent-head-r387' in k][0]
key2 = [k for k in sections if k.endswith('second-scene/evidence/kura.log')][0]
rows = sections[key380]
assert len(rows) == 9, rows
assert [re.search(r'container (\d)', l).group(1) for l in rows] == list('123456789')
assert [int(re.search(r'graceful-stop-lines-before: (\d)', l).group(1)) for l in rows[1:]] == [0, 0, 0, 3, 0, 8, 5, 0]
assert rows[1].startswith('2026-12-07T13:47:28,878') and rows[5].startswith('2026-12-07T13:52:38,910')
r387 = sections[key387]
assert len(r387) == 5 and [int(re.search(r'graceful-stop-lines-before: (\d)', l).group(1)) for l in r387[1:]] == [0, 5, 0, 0], r387
own = sections[key2]
assert len(own) == 2 and 'graceful-stop-lines-before: 0' in own[1] and own[1].startswith('2026-12-07T22:27:40,703'), own
r380_dir = os.path.join(here, '..', 'firewall-disposition-r380')
pending = open(os.path.join(r380_dir, 'evidence', 'scene-attempt-2-adopt-receipt-refused-by-the-worker', 'foreign-pending-1.log'), encoding='utf-8').read()
assert re.search(r'Dec  7 13:47 .*pending\.json', pending), pending
order = open(os.path.join(r380_dir, 'evidence', 'scene-attempt-2-adopt-receipt-refused-by-the-worker', 'exit-codes.tsv'), encoding='utf-8').read().split('\n')
assert order.index('putfw-baseline\t0') + 1 == order.index('foreign-pending-1\t0') and order.index('channel-install-boot\t0') + 1 == order.index('putfw-baseline\t0')
driver = open(os.path.join(r380_dir, 'control', 'run.sh'), encoding='utf-8').read()
i = driver.index('record foreign-pending-1 ')
assert 'cold_paired closed-a' in driver[i:i + 200], driver[i:i + 200]
assert 'putfw baseline' in driver[i - 120:i]
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R390: the unexplained Kura restart of R380 attempt 2 was the driver\'s own cold boot after foreign-pending-1 (a cold '
      'boot leaves no Framework stop lines in this product); reproduced 24 times in both orders on the release set, after '
      'a cold boot in the second scene, with no restart, no OOM kill and no JVM error file; 8/12')
