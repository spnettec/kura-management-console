#!/usr/bin/env python3
# R381 host driver, phase 4 of the six-component matrix, with the successors built from the branch heads (R381): for
# every dependency-closed subset, the first install of the release set, then each package of the subset upgraded with
# its maintainer scripts interrupted (Core and the Agent after unpack - no postinst has run, R362; the addons with the
# sibling registry lock held, the postinst gives up waiting - half-configured, R363/R364), a cold boot in that state,
# a reading, dpkg --configure, a reading; a final cold boot with every package at its successor.
# A boot whose root device number changed is refused on the R374 path and, with the R380 Networking, left closed until
# a boot pairs its Root again: the driver boots again (at most six times) before it resumes a Networking package and
# before the final reading. Subsets with Networking are meant to run one at a time (the overlay keeps the number 44
# when the host is quiet).
#   python3 -B driver-interrupt-b.py [workers] [subset ...]
import concurrent.futures
import io
import json
import os
import pathlib
import re
import secrets
import subprocess
import sys
import tarfile
import threading
import time

SCENE = pathlib.Path(__file__).resolve().parents[1]
BASE = SCENE.parent
EV = SCENE / 'evidence' / 'phase4b'
EV.mkdir(parents=True, exist_ok=True)
SUCC = {'C': 'core', 'A': 'agent', 'N': 'networking', 'G': 'gwt', 'D': 'deployment', 'W': 'wires'}
NAMES = {'A': 'agent', 'C': 'core', 'N': 'networking', 'G': 'gwt', 'D': 'deployment', 'W': 'wires'}
IMAGE = 'sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643'
DOCKER = ['docker', '--context', 'orbstack']
PINS = {}
for row in (BASE / 'phantom-fresh-r373/control/input-pins.tsv').read_text().splitlines():
    role, digest, revision, source = row.split('\t')
    PINS[role] = (digest, revision, BASE / source)
ENV = {'CORE': 'core', 'AGENT': 'agent', 'NETWORKING': 'networking', 'GWT': 'gwt', 'DEPLOYMENT': 'deployment', 'WIRES': 'wires'}
LOCK = threading.Lock()
ENTRY = '''
test "$(cat /proc/self/cgroup)" = "0::/"
test "$(findmnt -n -o PROPAGATION /)" = private
test "$(findmnt -n -o FSTYPE /run)" = tmpfs
test "$(findmnt -n -o PROPAGATION /proc/sys)" = private
test "$(readlink /proc/self/ns/net)" = "$(readlink /proc/1/ns/net)"
mount --bind /proc/sys/net /proc/sys/net
mount -o remount,bind,rw /proc/sys/net
mount --make-shared /run
mount -o remount,rw /sys/fs/cgroup
exec /sbin/init --log-target=console
'''
SUBSETS = ['A'] + [('A' if a else '') + 'C' + ''.join(c for i, c in enumerate('NGDW') if mask >> i & 1) for a in (0, 1) for mask in range(16)]


def successor(role):
    import glob
    base = SCENE.parent
    if role == 'C':
        return base / 'undefined-pid-r379/artifacts/kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb'                # the branch head (R379)
    if role == 'N':
        return base / 'firewall-disposition-r380/artifacts/networking-r380.deb'                                     # the branch head (R380)
    if role == 'A':
        return base / 'eth-adoption-r335/artifacts-r335/agent-deb/kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb'      # the branch head (a new source cohort)
    return base / 'component-upgrade-r354/artifacts' / {'G': 'kura-management-ui-r354.deb', 'D': 'kura-deployment-r354.deb', 'W': 'kura-wires-r354.deb'}[role]


def say(*parts):
    with LOCK:
        print(time.strftime('%H:%M:%S'), *parts, flush=True)


def record(sub, label, cmd, stdin=None, check=True):
    folder = EV / sub
    proc = subprocess.run(cmd, input=stdin, capture_output=True)
    (folder / (label + '.log')).write_bytes(proc.stdout + proc.stderr)
    with LOCK:
        with open(folder / 'exit-codes.tsv', 'a') as f:
            f.write('%s\t%d\n' % (label, proc.returncode))
    if check and proc.returncode:
        raise RuntimeError('%s/%s exit %d: %s' % (sub, label, proc.returncode, (proc.stdout + proc.stderr)[-400:].decode('utf-8', 'replace')))
    return proc


def g(cid, *cmd, check=True):
    return DOCKER + ['exec', '-i', cid] + list(cmd)


def cold(cid, has_core):
    subprocess.run(g(cid, 'systemctl', 'poweroff', '--no-block'), capture_output=True)
    for _ in range(145):
        if subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}}', cid], capture_output=True, text=True).stdout.strip() == 'exited':
            break
        time.sleep(1)
    state = subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}} {{.State.ExitCode}}', cid], capture_output=True, text=True).stdout.strip()
    if state != 'exited 0':
        raise RuntimeError('poweroff state ' + state)
    subprocess.run(DOCKER + ['start', cid], capture_output=True, check=True)
    for _ in range(120):
        units = ['dbus'] + (['kura'] if has_core else [])
        if all(subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', u), capture_output=True).returncode == 0 for u in units):
            break
        time.sleep(2)
    time.sleep(25)


def readings(sub, cid, tag, expect=None, mode=None):
    r = record(sub, 'read-' + tag, g(cid, 'python3', '/srv/yofc-r376/read.py', tag, expect if expect is not None else sub, 'interrupted', mode if mode else '', ), check=False)
    text = r.stdout.decode('utf-8', 'replace') + r.stderr.decode('utf-8', 'replace')
    verdict = re.search(r'^VERDICT (.*)$', text, re.M)
    summary = re.search(r'^R376 (\{.*\})$', text, re.M)
    record(sub, 'main-' + tag, g(cid, 'bash', '/srv/yofc-r376/main.sh', sub), check=False)
    record(sub, 'fw-' + tag, g(cid, 'bash', '/srv/yofc-r376/fw.sh', tag), check=False)
    if not verdict:
        if 'the HTTPS listener did not come up' in text:
            verdict_text = 'FAIL the HTTPS listener did not come up within 90 s (Kura Main not serving: see main-*.log and the Kura log)'
        else:
            verdict_text = 'FAIL reading script error: ' + text.strip().splitlines()[-1][:200]
    else:
        verdict_text = verdict.group(1)
    return {'verdict': verdict_text, 'summary': json.loads(summary.group(1)) if summary else None}


def root_device(cid):
    return subprocess.run(g(cid, 'stat', '-c', '%d', '/'), capture_output=True, text=True).stdout.strip()


def same_device_boot(sub, cid, base, label, has_core, limit=8):
    """The upgrade capture Core's preinst writes, the fence of a Deployment upgrade, the firewall publication history
    and the Agent's receipts all bind the root device number of the boot they were written in (R374 and its siblings;
    R381 phase 4b: 'Deployment history requires the original upgrade capture' after a boot with another number).
    An overlay Root does not keep that number across boots while other containers run, so boot again - without
    waiting for Kura - until the installation boot's number is back, at most `limit` times."""
    tries = 0
    while root_device(cid) != base and tries < limit:
        tries += 1
        subprocess.run(g(cid, 'systemctl', 'poweroff', '--no-block'), capture_output=True)
        for _ in range(145):
            if subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}}', cid], capture_output=True, text=True).stdout.strip() == 'exited':
                break
            time.sleep(1)
        if subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}} {{.State.ExitCode}}', cid], capture_output=True, text=True).stdout.strip() != 'exited 0':
            raise RuntimeError('poweroff state ' + subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}}', cid], capture_output=True, text=True).stdout.strip())
        subprocess.run(DOCKER + ['start', cid], capture_output=True, check=True)
        for _ in range(120):
            if subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'dbus'), capture_output=True).returncode == 0:
                break
            time.sleep(2)
        record(sub, 'device-%s-%d' % (label, tries), g(cid, 'stat', '-c', 'Root %d:%i', '/'), check=False)
    if tries:
        for _ in range(120):
            if not has_core or subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
                break
            time.sleep(2)
        time.sleep(25)
    return root_device(cid) == base, tries


def one(sub):
    folder = EV / sub
    folder.mkdir(parents=True, exist_ok=True)
    name = 'yofc-matrix-r381-p4-%s-20261207' % sub.lower()
    result = {'subset': sub, 'steps': []}
    try:
        create = record(sub, 'create', DOCKER + ['create', '--name', name, '--hostname', name, '--label', 'org.yofc.kura.fixture=r376-matrix',
                        '--network', 'none', '--cgroupns', 'private', '--cap-add', 'SYS_ADMIN', '--cap-add', 'NET_ADMIN', '--cap-add', 'SYS_PTRACE',
                        '--tmpfs', '/run', '--tmpfs', '/run/lock', '--tmpfs', '/tmp:rw,nosuid,nodev,exec', '--memory', '1900m', '--cpus', '1.5', '-t',
                        '--entrypoint', '/bin/sh', IMAGE, '-ec', ENTRY], check=False)
        cid = create.stdout.decode().strip()
        if create.returncode or not re.fullmatch(r'[0-9a-f]{64}', cid):
            raise RuntimeError('create failed: ' + create.stderr.decode()[-300:])
        (folder / 'id').write_text(cid + '\n')
        mid = secrets.token_hex(16)
        data = (mid + '\n').encode()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w') as t:
            info = tarfile.TarInfo('etc/machine-id'); info.size = len(data); info.mode = 0o444; info.mtime = 0
            t.addfile(info, io.BytesIO(data))
        record(sub, 'identity', DOCKER + ['cp', '-', cid + ':/'], stdin=buf.getvalue(), check=False)
        record(sub, 'start', DOCKER + ['start', cid], check=False)
        for _ in range(60):
            if subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'dbus'), capture_output=True).returncode == 0:
                break
            time.sleep(1)
        record(sub, 'base', g(cid, 'bash', '-ec', 'set -e; systemctl is-active dbus; cat /etc/debian_version; dpkg --print-architecture; readlink /proc/1/exe; '
                                                 'hostname; stat -c "Root %d:%i" /; sha256sum /etc/machine-id; test ! -e /opt/eclipse/kura; '
                                                 'install -d -m 700 /srv/yofc-r376 /srv/yofc-r376/packages /srv/yofc-r376/empty-sources'), check=False)
        for role, (_, _, source) in PINS.items():
            if role in ENV.values() or role in ('deps-ssh', 'deps-nft'):
                record(sub, 'stage-' + role, DOCKER + ['cp', str(source), cid + ':/srv/yofc-r376/%s.deb' % role], check=False)
        for f in ('install-subset.sh', 'interrupt-b.sh', 'read.py', 'main.sh', 'fw.sh'):
            record(sub, 'stage-' + f, DOCKER + ['cp', str(SCENE / 'control' / f), cid + ':/srv/yofc-r376/' + f], check=False)
        env = ['docker', '--context', 'orbstack', 'exec'] + sum([['-e', '%s_SHA=%s' % (k, PINS[v][0])] for k, v in ENV.items()], []) + [cid, 'bash', '/srv/yofc-r376/install-subset.sh', sub]
        ins = record(sub, 'install', env, check=False)
        result['install_rc'] = ins.returncode
        if ins.returncode == 0:
            has_core = 'C' in sub
            for _ in range(120):
                if not has_core or subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
                    break
                time.sleep(2)
            time.sleep(25)
            first = readings(sub, cid, 'install-boot')
            result['boots'] = [first]
            base = ((first['summary'] or {}).get('root') or '').split()[-1].split(':')[0]     # 'Root 44:15173755' -> '44'
            needs_pairing = has_core                      # every interrupted upgrade binds the Root device number (see same_device_boot)
            for role in ('C', 'N', 'G', 'D', 'W', 'A'):
                if role not in sub or (role == 'A' and 'C' not in sub):
                    continue                                     # an agent-only gateway cannot upgrade at all (phase 2)
                step = {'role': role, 'method': 'unpack' if role in ('C', 'A') else 'registry lock held, postinst gives up'}
                ok, tries = (same_device_boot(sub, cid, base, 'before-' + role, has_core) if needs_pairing else (True, 0))
                step['device_boots'] = tries
                if not ok:
                    step['blocked'] = 'root device number did not return to the installation boot one in %d boots: package maintenance would be refused (R374)' % tries
                    result['steps'].append(step)
                    continue
                record(sub, 'stage-succ-' + role, DOCKER + ['cp', str(successor(role)), cid + ':/srv/yofc-r376/succ-%s.deb' % SUCC[role]], check=False)
                st = record(sub, 'stop-' + role, g(cid, 'bash', '/srv/yofc-r376/interrupt-b.sh', sub, NAMES[role], 'stop'), check=False)
                step['stop_rc'] = st.returncode
                if st.returncode == 0:
                    cold(cid, has_core and role not in ('C', 'D', 'N'))    # an unpacked Core or a half-configured Deployment or Networking holds Kura back
                    step['interrupted'] = readings(sub, cid, 'interrupted-' + role, sub, role)
                    ok, tries = (same_device_boot(sub, cid, base, 'resume-' + role, has_core) if needs_pairing else (True, 0))
                    step['device_boots_resume'] = tries
                    if not ok:
                        step['blocked_resume'] = 'root device number did not return in %d boots; resume not attempted (R374)' % tries
                        result['steps'].append(step)
                        continue
                    re_ = record(sub, 'resume-' + role, g(cid, 'bash', '/srv/yofc-r376/interrupt-b.sh', sub, NAMES[role], 'resume'), check=False)
                    step['resume_rc'] = re_.returncode
                    if re_.returncode == 0:
                        for _ in range(120):
                            if not has_core or subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
                                break
                            time.sleep(2)
                        time.sleep(25)
                        step['resumed'] = readings(sub, cid, 'resumed-' + role, sub)
                result['steps'].append(step)
            cold(cid, has_core)
            boot = readings(sub, cid, 'final-cold-1', sub)
            result['boots'].append(boot)
            extra = 1
            closed = subprocess.run(g(cid, 'test', '-e', '/var/lib/kura-legacy-firewall/boot-restore/closed-fallback.json'), capture_output=True).returncode == 0
            result['closed_fallback_after_final_boot'] = closed
            while extra < 7 and has_core and closed:
                # R380: the final boot was refused and the gateway left closed; boot again until the Root pairs
                extra += 1
                cold(cid, has_core)
                boot = readings(sub, cid, 'final-cold-%d' % extra, sub)
                result['boots'].append(boot)
                closed = subprocess.run(g(cid, 'test', '-e', '/var/lib/kura-legacy-firewall/boot-restore/closed-fallback.json'), capture_output=True).returncode == 0
            result['final_boot_closed_first'] = result['closed_fallback_after_final_boot']
            result['final_paired'] = has_core and not closed
        guest = EV / sub / 'guest'
        guest.mkdir(exist_ok=True)
        pack = subprocess.run(g(cid, 'tar', '-cf', '-', '--exclude=./packages', '--exclude=./*.deb', '--exclude=*password*', '--exclude=https-*.pem', '-C', '/srv/yofc-r376', '.'), capture_output=True)
        if pack.returncode == 0:
            subprocess.run(['tar', '-xf', '-', '-C', str(guest)], input=pack.stdout, check=True)
        klog = subprocess.run(DOCKER + ['cp', cid + ':/var/log/kura.log', str(folder / 'kura.log')], capture_output=True)
        subprocess.run(g(cid, 'systemctl', 'poweroff', '--no-block'), capture_output=True)
        for _ in range(145):
            if subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}}', cid], capture_output=True, text=True).stdout.strip() == 'exited':
                break
            time.sleep(1)
        state = subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}} {{.State.ExitCode}} {{json .Mounts}}', cid], capture_output=True, text=True).stdout.strip()
        (folder / 'park.log').write_text(state + '\n')
        subprocess.run(DOCKER + ['rm', cid], capture_output=True, check=True)
    except Exception as error:                                      # recorded; the matrix goes on
        result['error'] = str(error)
    with LOCK:
        with open(EV / 'results-interrupt.jsonl', 'a') as f:
            f.write(json.dumps(result, sort_keys=True) + '\n')
    say(sub, 'install', result.get('install_rc'), [(s['role'], s.get('stop_rc'), s.get('blocked', s.get('blocked_resume', ''))[:50], (s.get('interrupted') or {}).get('verdict', '')[:40], s.get('resume_rc'), (s.get('resumed') or {}).get('verdict', '')[:40]) for s in result.get('steps', [])], [((b['summary'] or {}).get('root'), b['verdict'][:60]) for b in result.get('boots', [])], result.get('error', '')[:200])
    return result


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    wanted = sys.argv[2:] or SUBSETS
    assert all(w in SUBSETS for w in wanted), [w for w in wanted if w not in SUBSETS]
    done = set()
    if (EV / 'results-interrupt.jsonl').exists():
        done = {json.loads(l)['subset'] for l in (EV / 'results-interrupt.jsonl').read_text().splitlines() if l}
    todo = [w for w in wanted if w not in done]
    say('phase 4b: %d subsets to run, %d already recorded, %d workers' % (len(todo), len(done), workers))
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        outcomes = list(pool.map(one, todo))
    bad = [o for o in outcomes if o.get('install_rc') or o.get('error') or any(s.get('stop_rc') or s.get('resume_rc') or 'blocked' in s or 'blocked_resume' in s or not (s.get('interrupted') or {}).get('verdict', 'PASS').startswith('PASS') or not (s.get('resumed') or {}).get('verdict', 'PASS').startswith('PASS') for s in o.get('steps', [])) or any(not b['verdict'].startswith('PASS') for b in o.get('boots', [])) or o.get('final_paired') is False]
    say('done: %d subsets, %d with a failure' % (len(outcomes), len(bad)))
    for o in bad:
        say('  ', o['subset'], o.get('error', '')[:160], [b['verdict'][:160] for b in o.get('boots', [])])


if __name__ == '__main__':
    main()
