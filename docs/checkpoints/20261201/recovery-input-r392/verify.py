"""R392-R397, read-only: on the release set the staged recovery input path keeps both a root-staged and an Agent-staged
input byte for byte across Core remove -> cold boot -> purge -> cold boot -> reinstall (the purge path of parent 3 that
had only pre-tag evidence), and it cannot be used on a fresh gateway with the released Core: the recovery-input service
is conditioned on the spool its own program creates, so the first Agent request ends as UNKNOWN and leaves the socket
unit failed with trigger-limit-hit. Three further defects were found while fixing it, each verified on a fresh build;
the final Core (kura 995be9ce0b) passes all 33 steps of the path; kura-recovery-main is left as released because its
directory is the flag of a controlled recovery selection."""
import hashlib
import json
import os
import re
import subprocess

here = os.path.dirname(os.path.abspath(__file__))
ws = '/Users/heyoulin/iot-kura-develop/git'
def log(scene, name):
    return open(os.path.join(here, scene, 'evidence', name), encoding='utf-8', errors='replace').read()
def codes(scene):
    rows = [l.split('\t') for l in log(scene, 'exit-codes.tsv').splitlines() if l]
    return dict(rows)
SNAP = '8b22d2e6a4e7f2ff748e9fb4d0c624fa236c200abcfdd3452313ca0d06fafa4f'

# ---- R392: the release Core as tagged
c = codes('finding-r392')
assert len(c) == 29 and {k for k, v in c.items() if v != '0'} == {'stage-recovery', 'recovery-after-core-reinstall'}, c
assert c['stage-recovery'] == '5' and c['recovery-after-core-reinstall'] == '1'
t = log('finding-r392', 'stage-recovery.log')
assert 'spool before staging:  (absent)' in t and 'Native agent setup refused: Snapshot operation refused: UNKNOWN' in t, t
t = log('finding-r392', 'diag-recovery-input-socket.log')
assert t.count('Snapshot operation refused: CONFLICT') == 3 and t.count('trigger-limit-hit') >= 2, t
t = log('finding-r392', 'diag-stage-root.log')
assert 'rc=0' in t and t.count('"restoreId":"rec-d82f672b-c5f6-4a7d-a03a-9e041f4047e1"') == 2 and 'RECOVERY_INPUT_STAGED' in t, t
assert '-rw------- 1 root root 14607' in t and 'receipt.json' in t
t = log('finding-r392', 'diag-agent-status-with-spool.log')
assert 'socket active service inactive' in t and 'Snapshot operation refused: FORBIDDEN' in t and 'socket after: active service: active' in t, t
t = log('finding-r392', 'diag-agent-path-with-grant.log')
assert '"state":"RECOVERY_INPUT_GRANTED"' in t and '"state": "RECOVERY_INPUT_STAGED"' in t and t.count('"state": "RECOVERY_INPUT_STAGED"') == 2, t
ROOT1, AGENT1 = 'rec-d82f672b-c5f6-4a7d-a03a-9e041f4047e1', 'rec-52379b62-b1e6-4dcc-a755-e37d38e2bdbe'
RECPT = {'18c90b7ed19eeb294ddaf27e758d88179923fc8e6ae7fa610bf7c29a26c51888', '23efedb87f13442d84faa0bc736fd554b4b98d8b28e96174e5bb682197da10f1'}
for phase in ('remove-core', 'cold-removed', 'purge-core', 'cold-purged', 'recovery-after-siblings'):
    t = log('finding-r392', phase + '.log')
    assert 'spool /var/lib/kura-recovery-input: present' in t and ROOT1 in t and AGENT1 in t, phase
    lines = [l.split()[0] for l in t.splitlines() if re.match(r'^[0-9a-f]{64}  \./', l)]
    assert set(lines) == RECPT | {SNAP} and len(lines) == 4, (phase, lines)
t = log('finding-r392', 'purge-core.log')
assert 'dpkg-purge-core=0' in t and 'retained: absent' in t and "'state': 'MAINTENANCE'" in t and 'the encryption key is byte-identical to the baseline' in t, t
t = log('finding-r392', 'cold-purged.log')
assert 'D-Bus id changed across the second cold boot' in t
t = log('finding-r392', 'after-core-reinstall-readings.log')
assert t.count('Snapshot operation refused: FORBIDDEN') == 1 and t.count('"restoreId":"%s"' % ROOT1) == 1 and t.count('"restoreId":"%s"' % AGENT1) == 1 and t.count('"restoreId": "%s"' % AGENT1) == 1, t
t = log('finding-r392', 'final-state.log')
assert all(p in t for p in ('kura-core installed 6.0.0+api2~git20261207121054.1a23894-1', 'kura-networking installed 3.0.0~git20261207212819.3b40be2-386',
                            'kura-management-agent installed 0.1.0~r335.23508ca-1', 'audit empty', 'Root 44:15782277 now 44:15782277')), t

# ---- the fix in kura: four commits on the branch after the tag, each built with the release recipe
FINAL = '995be9ce0b28faa2496b8035b69e47a5eafa9e24'
COMMIT = {'build-1-3da3c864': '3da3c864d44bf7f7c7a77d1dfe866bcc5276980e', 'build-2-13e0897d': '13e0897d765ac90cf6783af04c68a2a679c21b06',
          'build-3-4cbff53e': '4cbff53e81a6a5467f3bb36ebf5a80989832cb05', 'build-4-995be9ce': FINAL}
SHA = {'build-1-3da3c864': '539afce677a12d9eae8154e82656d3989138ff49bf0e4276775499bfaa258ce8', 'build-2-13e0897d': 'a19f1dfc3d8f342ef74e130fddfed2b537a8c4f99255efce525c30a06ee69cc3',
       'build-3-4cbff53e': '3ebefc58484f67fd826a25d9112470b8f0dd6c0c70142013f10fab0eeaaf9b6a', 'build-4-995be9ce': '7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9'}
for scene, rev in COMMIT.items():
    c = codes(scene)
    assert c == {'build-support': '0', 'core-reactor': '0', 'core-deb': '0'}, (scene, c)
    assert open(os.path.join(here, scene, 'evidence', 'core-revision')).read().strip() == rev, scene
    assert open(os.path.join(here, scene, 'evidence', 'core-sha256.txt')).read().startswith(SHA[scene] + '  kura_6.0.0+api2~git'), scene
for scene in ('build-1-3da3c864', 'build-2-13e0897d', 'build-4-995be9ce'):
    t = open(os.path.join(here, scene, 'evidence', 'core-deb-compare.txt')).read()
    assert '## File counts: new 659, release 659; only in new 0; only in release 0' in t and 'jars whose entries differ beyond MANIFEST.MF: 0 of 45' in t, scene
    assert 'differing files %d (jar 45)' % (48 if scene == 'build-1-3da3c864' else 49) in t, scene          # 3 or 4 non-jar files: the changed ones and the digest manifests
t = open(os.path.join(here, 'build-4-995be9ce', 'evidence', 'core-deb-compare.txt')).read()
assert 'bin/kura_native_recovery_input.py' in t and 'install/kura-recovery-input.service' in t and 'kura-recovery-main.service' not in t, t
def failing(path):
    return sorted(l for l in open(path, encoding='utf-8', errors='replace') if re.match(r'^(FAIL|ERROR): ', l))
before = failing(os.path.join(here, 'build-4-995be9ce', 'evidence', 'distrib-tests-linux-before.log'))
after = failing(os.path.join(here, 'build-4-995be9ce', 'evidence', 'distrib-tests-linux-after.log'))
assert len(before) == 370 and before == after, (len(before), len(after))
assert 'Ran 1311 tests' in open(os.path.join(here, 'build-4-995be9ce', 'evidence', 'distrib-tests-linux-after.log')).read()
assert open(os.path.join(here, 'build-2-13e0897d', 'evidence', 'unit-tests-linux-third-fix-count.txt')).read().strip() == '10'          # test_recovery_input in the Linux container
kura = os.path.join(ws, 'kura')
if os.path.isdir(os.path.join(kura, '.git')):
    def show(rev, path):
        return subprocess.run(['git', '-C', kura, 'show', '%s:%s' % (rev, path)], capture_output=True, text=True, check=True).stdout
    unit = show(FINAL, 'kura/distrib/src/main/resources/unfiltered/pkg/install/kura-recovery-input.service')
    assert 'StateDirectory=kura-recovery-input\n' in unit and 'StateDirectoryMode=0700\n' in unit and 'ConditionPathIsDirectory' not in unit and 'ReadWritePaths=' not in unit, unit
    main_final = show(FINAL, 'kura/distrib/src/main/resources/unfiltered/pkg/install/kura-recovery-main.service')
    main_release = show('1a23894fa9157b809fbe60a3d2e139d47ef68e6d', 'kura/distrib/src/main/resources/unfiltered/pkg/install/kura-recovery-main.service')
    assert main_final == main_release and 'ConditionPathIsDirectory=/var/lib/kura-recovery-launch' in main_final
    handler = show(FINAL, 'kura/distrib/src/main/resources/unfiltered/pkg/bin/kura_native_recovery_input.py')
    assert "if not os.path.lexists(recovery.spool):\n            raise Failure('FORBIDDEN')" in handler, handler
    tag_now = subprocess.run(['git', '-C', kura, 'rev-parse', 'v2026.12.0-yofc^{commit}'], capture_output=True, text=True).stdout.strip()
    if tag_now != '1a23894fa9157b809fbe60a3d2e139d47ef68e6d':
        # the tag moved on by a later user decision; that move is on record in the release manifest
        release = json.load(open(os.path.join(ws, 'kura-management-console/docs/releases/v2026.12.0-yofc/manifest.json'), encoding='utf-8'))
        assert tag_now == release['components']['core']['revision'] and any(a.get('repository') == 'kura' and a['previous']['revision'] == '1a23894fa9157b809fbe60a3d2e139d47ef68e6d'
               and a['previous']['deb']['sha256'] == 'fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535' for a in release['amendments']), tag_now
    assert subprocess.run(['git', '-C', kura, 'merge-base', '--is-ancestor', FINAL, 'heyoulin-kura'], capture_output=True).returncode == 0

# ---- the verification rounds, each on a fresh container with the release set and the build of that commit
def fresh_read(scene):
    t = log(scene, 'fresh-status.log')
    assert 'socket: active result=success' in t and 'service: Result=success NRestarts=0 ExecMainStatus=0 ActiveState=active' in t, scene
    return t
t = fresh_read('verify-1-first-fix'); assert 'Snapshot operation refused: UNKNOWN' in t and 'spool /var/lib/kura-recovery-input: absent' in t, t
assert codes('verify-1-first-fix')['stage-recovery'] == '1'
t = fresh_read('verify-2-second-fix'); assert 'named refusal: FORBIDDEN' in t, t
t = log('verify-2-second-fix', 'stage-recovery.log'); assert 'RECOVERY_INPUT_GRANTED' in t and 'Snapshot operation refused: UNKNOWN' in t and 'staged by the Agent' not in t, t
t = log('verify-2-second-fix', 'diag-second-defects.log')
assert 'Read-only file system' in t and 'trigger-limit-hit' in t and t.count('CONFLICT') == 1, t
t = fresh_read('verify-3-statedirectory-both'); assert 'named refusal: FORBIDDEN' in t, t
t = log('verify-3-statedirectory-both', 'stage-recovery.log'); assert 'staged by the Agent' in t and "'state': 'RECOVERY_INPUT_STAGED'" in t, t
t = log('verify-3-statedirectory-both', 'recovery-main-fresh.log'); assert 'Snapshot operation refused: FORBIDDEN' in t and 'recovery-main socket: active result=success' in t, t
c = codes('verify-3-statedirectory-both'); assert c['start-kura-after-dependency-removal'] == '1', c
t = log('verify-3-statedirectory-both', 'diag-kura-start-refused-by-launch-dir.log')
assert 'Result=exec-condition' in t and 'Controlled recovery selection is already used, stale, or invalid' in t, t
# ---- R396: the final Core, 33 steps, all 0
c = codes('verify-4-final')
assert len(c) == 33 and all(v == '0' for v in c.values()), c
t = fresh_read('verify-4-final'); assert 'named refusal: FORBIDDEN' in t and 'spool /var/lib/kura-recovery-input: present []' in t, t
t = log('verify-4-final', 'stage-recovery.log')
assert 'RECOVERY_INPUT_GRANTED' in t and "'state': 'RECOVERY_INPUT_STAGED'" in t and 'recovery-input-status (stage-recovery):' in t and SNAP in t, t
t = log('verify-4-final', 'stage-recovery-root.log')
assert 'staged by the root command; original returns the same receipt' in t and "'state': 'RECOVERY_INPUT_STAGED'" in t, t
AGENT = re.search(r"staged by the Agent: \{'restoreId': '(rec-[0-9a-f-]+)'", log('verify-4-final', 'stage-recovery.log')).group(1)
ROOT = re.search(r"same receipt: \{'restoreId': '(rec-[0-9a-f-]+)'", log('verify-4-final', 'stage-recovery-root.log')).group(1)
def staged_files(scene, phase):
    t = log(scene, phase + '.log')
    assert 'spool /var/lib/kura-recovery-input: present' in t and AGENT in t and ROOT in t, phase
    lines = [l.split()[0] for l in t.splitlines() if re.match(r'^[0-9a-f]{64}  \./', l)]
    assert len(lines) == 4 and SNAP in lines and (not phase.startswith('recovery-after') or 'recovery-input socket: active service: active' in t), (phase, lines)   # without Core the units are gone
    return lines
final = staged_files('verify-4-final', 'recovery-after-siblings')
for phase in ('remove-core', 'cold-removed', 'purge-core', 'cold-purged', 'recovery-after-core-reinstall'):
    assert staged_files('verify-4-final', phase) == final, phase
for phase in ('recovery-after-core-reinstall', 'recovery-after-siblings'):
    t = log('verify-4-final', phase + '.log')
    assert 'after the maintenance the Agent reads the original staged input: True' in t and t.count("'state': 'RECOVERY_INPUT_STAGED'") == 3, phase      # the Agent's read and the two root originals
for name in ('restore-id', 'restore-id-2'):          # the guest phase writes recovery-after-* files; the second invocation is the last
    assert json.load(open(os.path.join(here, 'verify-4-final', 'evidence', 'guest', 'recovery-original-recovery-after-%s.json' % name)))['state'] == 'RECOVERY_INPUT_STAGED'
assert json.load(open(os.path.join(here, 'verify-4-final', 'evidence', 'guest', 'recovery-status-recovery-after.json')))['state'] == 'RECOVERY_INPUT_STAGED'
t = log('verify-4-final', 'purge-core.log'); assert 'dpkg-purge-core=0' in t and 'retained: absent' in t, t
t = log('verify-4-final', 'cold-purged.log'); assert 'D-Bus id changed across the second cold boot' in t
t = log('verify-4-final', 'final-state.log'); assert 'audit empty' in t and 'kura-networking installed 3.0.0~git20261207212819.3b40be2-386' in t and 'Root 44:16196539 now 44:16196539' in t, t
t = log('verify-4-final', 'recovery-main-observe.log')
assert 'Snapshot operation refused: CONFLICT' in t and 'after: recovery-main socket failed trigger-limit-hit' in t and "cannot access '/var/lib/kura-recovery-launch'" in t, t
for scene in ('verify-1-first-fix', 'verify-2-second-fix', 'verify-4-final', 'finding-r392'):
    t = log(scene, 'container-removed.log'); assert 'orbstack VMs identical' in t and 'parallels VMs identical' in t, scene
assert 'removed container yofc-recovery-input-verify-r395-20261208' in log('verify-3-statedirectory-both', 'container-removed.log')   # its teardown ran while a transient test container existed; the VM list is compared by the next round
# ---- R397: the four-gateway final verification with the candidate Core, the other five packages and the console as tagged
fg = 'four-gateway-r397/evidence/'
m = json.load(open(os.path.join(here, fg, 'run', 'gateway-manifest.json'), encoding='utf-8'))
assert m['core'] == {'deb': m['core']['deb'], 'sha256': SHA['build-4-995be9ce'], 'revision': FINAL} and m['core']['deb'].endswith('kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb')
r391 = json.load(open(os.path.join(here, '..', 'four-gateway-r391', 'evidence', 'run5', 'gateway-manifest.json'), encoding='utf-8'))
for k in ('agent', 'networking', 'gwt', 'deployment', 'wires', 'console'):
    assert m[k] == r391[k], k
steps = open(os.path.join(here, fg, 'run', 'steps.tsv'), encoding='utf-8').read()
assert '\tFAIL\t' not in steps
ok = re.findall(r'^\d\d:\d\d:\d\d\tOK\t(\S+)', steps, re.M)
assert ok == ['wipe', 'ca', 'console'] + [x for g in range(1, 5) for x in ('install-yofc-gw-%d' % g, 'enroll-yofc-gw-%d' % g)] + ['verify'], ok
for g in range(1, 5):
    assert SHA['build-4-995be9ce'] in [l for l in steps.splitlines() if f'\tinstall-yofc-gw-{g}\t' in l][0]
vt = open(os.path.join(here, fg, 'run', 'verify.txt'), encoding='utf-8').read()
assert vt.count('online=True  kuraAvailable=True') == 4 and 'total=4 online=4 kura_available=4' in vt
scan = json.load(open(os.path.join(here, fg, 'run', 'scan.json'), encoding='utf-8'))
assert scan['errors'] == [] and len(scan['warnings']) == 40 and scan['warningKinds'] == {'update-rc.d: warning: start and stop actions are no longer supported; falling back to defaults': 16, 'dpkg-statoverride: warning: --update given but /var/log/chrony does not exist': 4}
assert 'ALL STEPS PASSED' in open(os.path.join(here, fg, 'run', 'transcript.log'), encoding='utf-8').read().splitlines()
res = open(os.path.join(here, fg, 'run', 'RESULT.md'), encoding='utf-8').read()
for needle in ('12 步，12 步 OK，0 步失败', '4/4 台 online=True 且 kuraAvailable=True', '0 行命中错误类模式', '四个独立 CSR、证书、绑定回执和在线身份均已核对'):
    assert needle in res, needle
CSR = {1: 'fb531e08-fbe2-44d0-ab25-c2f49c721cbe', 2: 'e1705a51-59a0-400e-bbfa-91552466a7b4', 3: 'adb68539-fe62-479c-ac41-64ff1c550678', 4: '489c8607-ed19-4cc4-956d-c460353d73a6'}
for g, csr in CSR.items():
    d = os.path.join(here, fg, 'gateway-enrollment', 'yofc-gw-%d' % g)
    assert 'gwt-admin-password' not in os.listdir(d) and f'\tenroll-yofc-gw-{g}\tKura CSR {csr} · Identity accepted locally' in steps, g
    assert 'BEGIN CERTIFICATE REQUEST' in open(os.path.join(d, 'gateway.csr')).read()
teardown = open(os.path.join(here, fg, 'scene', 'after-teardown'), encoding='utf-8').read()
assert teardown.startswith('orbstack machines:\nyofc-publication-r21-20261201') and 'r397 containers: 0' in teardown and 'listeners on 18443/18444/18999: 0' in teardown
assert open(os.path.join(here, fg, 'scene', 'r21-root-before')).read() == open(os.path.join(here, fg, 'scene', 'r21-root-after')).read()
assert open(os.path.join(here, fg, 'scene', 'before-docker')).read() == open(os.path.join(here, fg, 'scene', 'after-docker')).read()
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R392-R397: on the release set a root-staged and an Agent-staged recovery input survive Core remove, purge and '
      'reinstall byte for byte; the path was unusable on a fresh gateway (UNKNOWN, then the socket unit failed with '
      'trigger-limit-hit) until kura 995be9ce0b, verified in 33 steps, and the candidate Core passes the four-gateway final verification; kura-recovery-main stays as released; the Core '
      'tag move is recorded in the manifest if it happened; 8/12')
