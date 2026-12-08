"""R400, read-only: the recovery-main rough edge is fixed in the Kura service (1011f51307, after the release tag), not
in the Agent - the Agent-side check was disproved on the release set and reverted; the fix is tested, built, compared
with the release Core and verified on the release set with the released Agent. The four-gateway verification of the
candidate (R401) has not run yet: its first attempt stopped at the fourth step on OrbStack's image index."""
import hashlib, os, re, subprocess
here = os.path.dirname(os.path.abspath(__file__)); ev = os.path.join(here, 'evidence'); ws = '/Users/heyoulin/iot-kura-develop/git'
def log(rel): return open(os.path.join(ev, rel), encoding='utf-8', errors='replace').read()
def git(repo, *args): return subprocess.run(['git', '-C', os.path.join(ws, repo), *args], capture_output=True, text=True).stdout.strip()
CORE, AGENT_TAG = '1011f513076affca99e76d5e56311acc6e722d89', '23508cac83e678c2b5d32f1b9d6f611d82814b7b'
def codes(rel): return dict(l.split('\t') for l in log(rel).splitlines() if l)

# 1. the Agent-side attempt: every answer was the Agent's own, the socket was never reached once the directory existed
a = 'agent-attempt/'
assert codes(a + 'scene/exit-codes.tsv') == dict.fromkeys(
    ('protected-before create stage install identity-anchor installed-main baseline fresh-status recovery-main-fresh '
     'recovery-main-control').split(), '0') | {'recovery-main-present': '1'}
fresh = log(a + 'scene/recovery-main-fresh.log')
assert 'named refusal FORBIDDEN from 9 of 9 requests' in fresh and 'after 17 requests: socket active result=success' in fresh
control = log(a + 'scene/recovery-main-control.log')
assert 'after the raw request: socket failed result=trigger-limit-hit' in control and 'after reset-failed and start: socket active' in control
present = log(a + 'scene/recovery-main-present.log')
assert 'FORBIDDEN' in present and 'service ActiveState=inactive' in present and 'InvocationID=[]' in present
diag = log(a + 'scene/agent-namespace-diagnosis.log')
assert 'launch directory on the gateway: root:root 700' in diag and "ls: cannot access '/proc/2688/root/var/lib/kura-recovery-launch': No such file or directory" in diag
unit = log(a + 'agent-unit-at-tag.service')
shown = subprocess.run(['git', '-C', os.path.join(ws, 'kura-management-agent'), 'show', AGENT_TAG + ':packaging/kura-management-agent-v2.service'],
                       capture_output=True).stdout
assert shown == open(os.path.join(ev, a, 'agent-unit-at-tag.service'), 'rb').read()
assert 'TemporaryFileSystem=/etc/kura:ro /etc/kura-management-agent:ro /etc/kura-management-agent-runtime:ro /var/lib:ro\n' in unit
assert 'BindPaths=/var/lib/kura-management-agent-runtime\n' in unit and unit.count('BindPaths=') == 1 and 'BindReadOnlyPaths=' not in unit
assert '861 passed; 0 failed; 54 ignored' in log(a + 'linux-tests-full.log') and '861 passed; 0 failed; 54 ignored' in log(a + 'linux-tests-full-design-a.log')
deb = os.path.join(ev, a, 'kura-management-agent_0.1.0~r400.fc703d5-1_arm64.deb')
assert hashlib.sha256(open(deb, 'rb').read()).hexdigest() == 'e4f560d2bbafea127ca47c76760a4907d78087f46775314e4d0e84c8458b27b9'
assert git('kura-management-agent', 'log', '--format=%s', '-3').splitlines() == [
    'Revert "Answer an un-granted recovery Main request with FORBIDDEN before the launch directory exists"',
    'Answer an un-granted recovery Main request with FORBIDDEN before the launch directory exists',
    'Adopt a virtual Ethernet link as the ETHERNET role backend']
assert git('kura-management-agent', 'rev-parse', 'heyoulin-kura^{tree}') == git('kura-management-agent', 'rev-parse', AGENT_TAG + '^{tree}')

# 2. the Kura fix: commit, tests, package, comparison with the release Core
assert subprocess.run(['git', '-C', os.path.join(ws, 'kura'), 'merge-base', '--is-ancestor', CORE, 'heyoulin-kura']).returncode == 0
assert subprocess.run(['git', '-C', os.path.join(ws, 'kura'), 'merge-base', '--is-ancestor', CORE, 'heyoulin/heyoulin-kura']).returncode == 0
assert git('kura', 'show', '-s', '--format=%s', CORE) == 'Let the recovery Main service start before the launch directory exists'
build = 'core-fix/build/'
assert codes(build + 'exit-codes.tsv') == {'build-support': '0', 'core-reactor': '0', 'core-deb': '0'}
assert log(build + 'core-revision').strip() == CORE
assert log(build + 'core-sha256.txt').split() == ['1b0b91b5cc025938cdd388897a015565fea20fd84f016d88642c604643773124', 'kura_6.0.0+api2~git20261208144228.1011f51-1_arm64.deb']
def failing(rel):
    ids = set()
    for line in log(rel).splitlines():
        m = re.match(r'^(FAIL|ERROR): (\S+) \((\S+)\)', line)
        if m: ids.add(tuple(m.groups()))
    summary = [l for l in log(rel).splitlines() if l.startswith('Ran ')]
    return ids, summary
before, after = failing(build + 'distrib-tests-linux-before.log'), failing(build + 'distrib-tests-linux-after.log')
assert before[1] == ['Ran 1311 tests in 50.348s'] and after[1] == ['Ran 1313 tests in 50.464s'] and before[0] == after[0] and len(after[0]) == 370
compare = log(build + 'core-deb-compare.txt')
assert '## File counts: new 659, release 659; only in new 0; only in release 0' in compare
assert 'identical files 610; differing files 49 (jar 45); mode/owner differences 0' in compare
assert 'jars whose entries differ beyond MANIFEST.MF: 0 of 45' in compare
assert sorted(re.findall(r'non-jar differing: (\S+)', compare)) == sorted([
    './opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_native_recovery_main.py', './opt/eclipse/kura_6.0.0-SNAPSHOT_linux/install/kura-recovery-main.service',
    './opt/eclipse/kura_6.0.0-SNAPSHOT_linux/libexec/clock-broker/cohort.json', './opt/eclipse/kura_6.0.0-SNAPSHOT_linux/libexec/key-backup/manifest.json'])
# the first package, without the "-": the instance could not set up its mount namespace
first = 'core-fix/first-package/'
assert 'refused: CONFLICT' in log(first + 'scene/recovery-main-fresh.log') and 'status=226/NAMESPACE' in log(first + 'scene/namespace-failure-diagnosis.log')
assert 'trigger-limit-hit' in log(first + 'scene/namespace-failure-diagnosis.log') and 'socket=failed result=trigger-limit-hit' in log(first + 'scene/in-place-prefix-check.log')

# 3. the final package on the release set with the released Agent
v = 'core-fix/verify/'
c = codes(v + 'exit-codes.tsv')
assert set(c) == set(('protected-before create stage install identity-anchor installed-main baseline fresh-status recovery-main-fresh '
                      'recovery-main-control recovery-main-control-2 cold-booted recovery-main-present final-state park protected-after').split())
assert {k for k, value in c.items() if value != '0'} == {'recovery-main-control'}
baseline = log(v + 'baseline.log')
assert 'StartLimitIntervalSec=0\n' in baseline and 'ReadWritePaths=-/var/lib/kura-recovery-launch\n' in baseline and 'ConditionPathIsDirectory' not in baseline
assert 'kura-core installed 6.0.0+api2~git20261208144228.1011f51-1' in baseline and 'kura-management-agent installed 0.1.0~r335.23508ca-1' in baseline
fresh = log(v + 'recovery-main-fresh.log')
assert "Kura's named refusal FORBIDDEN on 9 of 9 requests" in fresh
assert 'after 17 requests: socket active result=success; service ActiveState=inactive Result=success ExecMainStatus=0' in fresh
assert len(re.findall(r'err=\[Native agent setup refused: Snapshot operation refused: FORBIDDEN', fresh)) == 9
control = log(v + 'recovery-main-control-2.log')
assert 'reply: {"error":"FORBIDDEN","schema":1}' in control and 'after the raw request: socket active result=success' in control
cold = log(v + 'cold-booted.log')
assert 'after the cold boot: socket active result=success; service ActiveState=inactive' in cold and 'FORBIDDEN' in cold
present = log(v + 'recovery-main-present.log')
assert 'sees it writable' in present and 'service ActiveState=active' in present and present.count('FORBIDDEN') >= 2
final = log(v + 'final-state.log')
assert 'audit empty' in final and 'kura-core installed 6.0.0+api2~git20261208144228.1011f51-1' in final and 'kura-management-agent installed 0.1.0~r335.23508ca-1' in final
removed = log(v + 'container-removed.log')
assert 'orbstack VMs identical' in removed and 'parallels VMs identical' in removed

# 4. the four-gateway verification of the candidate (R401): the first attempt stopped at its fourth step - OrbStack
#    could not fetch its image index (orbstack.in reset during the TLS handshake, through the local proxy), so nothing
#    of the release set ran on a gateway; the scene was torn down and the run is to be repeated
g = 'four-gateway-r401/attempt-1/'
run = log(g + 'run1.log')
assert '==> 04 网关 yofc-gw-1：准备虚拟机' in run and 'yofc-gw-1 创建状态不明确' in run and 'FAILED at: 04-gateway-install yofc-gw-1' in run
assert '00-run-all rc=1' in run and '==> 05' not in run
assert 'yofc-gw-1                      creating' in log(g + 'scene/after-run-orb')
assert log(g + 'create-yofc-gw-1.attempt1.log') == ''
probe = log(g + 'orbstack-index-probe.log')
assert probe.count('SSL_ERROR_SYSCALL in connection to orbstack.in:443') == 3 and 'c612:44c' in probe
assert subprocess.run(['git', '-C', os.path.join(ws, 'kura'), 'rev-parse', 'v2026.12.0-yofc^{commit}'], capture_output=True, text=True).stdout.strip() == '995be9ce0b28faa2496b8035b69e47a5eafa9e24'

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R400: the recovery-main rough edge is fixed in the Kura service (1011f51307, tested, built, compared with the '
      'release Core); on the release set with the released Agent every request before the launch directory exists is '
      "Kura's FORBIDDEN and the socket unit stays healthy; the Agent-side check was disproved and reverted; the "
      'release tag still points at 995be9ce0b - not moved')
