#!/usr/bin/env python3
# R376 host driver, phase 3: for every dependency-closed subset, the first install, then each package purged on its own
# (the others stay) with a cold boot while it is absent, then installed again; a final cold boot with the full subset.
# (Phase 2 header kept below for the shared code.)
# R376 host driver, phase 2: for every dependency-closed subset, the first install of phase 1, then every package of
# the subset upgraded to its same-source successor in one dpkg run with Kura stopped, readings after the upgrade and
# after a cold boot (the readings require the successor versions once the upgrade has run).
#   python3 -B driver.py [workers] [subset ...]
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
EV = SCENE / 'evidence' / 'phase3'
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
        return sorted(glob.glob(str(base / 'matrix-successors-r377/artifacts/kura_*_arm64.deb')))[-1]
    if role == 'N':
        return base / 'matrix-successors-r377/artifacts/networking-r377.deb'
    if role == 'A':
        return base / 'eth-adoption-r335/artifacts-r335/agent-deb/kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb'      # a new source cohort; the same-source rebuild is refused as "not a new update"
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


def readings(sub, cid, tag, expect=None):
    r = record(sub, 'read-' + tag, g(cid, 'python3', '/srv/yofc-r376/read.py', tag, expect if expect is not None else sub), check=False)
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


def same_device_boot(sub, cid, base, label, has_core, limit=6):
    """Package maintenance of Networking is refused while a publication is pending (R374: the Root scope includes the
    root device number). Cold-boot again, at most `limit` times, until the device number is the installation boot one."""
    tries = 0
    while root_device(cid) != base and tries < limit:
        tries += 1
        cold(cid, has_core)
        record(sub, 'device-%s-%d' % (label, tries), g(cid, 'stat', '-c', 'Root %d:%i', '/'), check=False)
    return root_device(cid) == base, tries


def one(sub):
    folder = EV / sub
    folder.mkdir(parents=True, exist_ok=True)
    name = 'yofc-matrix-r376-p3-%s-20261207' % sub.lower()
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
        for f in ('install-subset.sh', 'cycle-one.sh', 'read.py', 'main.sh', 'fw.sh'):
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
            order = [r for r in 'AWDGN' if r in sub] + (['C'] if 'C' in sub and not any(c in sub for c in 'NGDW') else [])
            result['steps'] = []
            # Only the package maintenance of Networking and Deployment is refused while a record of another root
            # device number is pending (R374); a subset with neither does not need the installation boot's number.
            needs_pairing = any(c in sub for c in 'ND')
            for role in order:
                step = {'role': role}
                ok, tries = (same_device_boot(sub, cid, base, 'before-' + role, has_core) if needs_pairing else (True, 0))
                step['device_boots'] = tries
                if not ok:
                    step['blocked'] = 'root device number did not return to the installation boot one in %d boots: package maintenance would be refused (R374)' % tries
                    result['steps'].append(step)
                    continue
                left = sub.replace(role, '')
                pu = record(sub, 'purge-' + role, g(cid, 'bash', '/srv/yofc-r376/cycle-one.sh', sub, NAMES[role], 'purge'), check=False)
                step['purge_rc'] = pu.returncode
                if pu.returncode == 0:
                    cold(cid, 'C' in left)
                    step['purged'] = readings(sub, cid, 'purged-' + role, left)
                    ok, tries = (same_device_boot(sub, cid, base, 'reinstall-' + role, has_core) if needs_pairing else (True, 0))
                    step['device_boots_reinstall'] = tries
                    if not ok:
                        step['blocked_reinstall'] = 'root device number did not return in %d boots; reinstall not attempted (R374)' % tries
                        result['steps'].append(step)
                        continue
                    re_ = record(sub, 'reinstall-' + role, g(cid, 'bash', '/srv/yofc-r376/cycle-one.sh', sub, NAMES[role], 'reinstall'), check=False)
                    step['reinstall_rc'] = re_.returncode
                    if re_.returncode == 0:
                        for _ in range(120):
                            if 'C' not in sub or subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
                                break
                            time.sleep(2)
                        time.sleep(25)
                        step['reinstalled'] = readings(sub, cid, 'reinstalled-' + role, sub)
                result['steps'].append(step)
            cold(cid, has_core)
            boot = readings(sub, cid, 'final-cold-1', sub)
            result['boots'].append(boot)
            extra = 1
            while extra < 3 and has_core and (boot['summary'] or {}).get('root') != base:
                extra += 1
                cold(cid, has_core)
                boot = readings(sub, cid, 'final-cold-%d' % extra, sub)
                result['boots'].append(boot)
            result['root_device_changed'] = extra > 1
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
        with open(EV / 'results-purge.jsonl', 'a') as f:
            f.write(json.dumps(result, sort_keys=True) + '\n')
    say(sub, 'install', result.get('install_rc'), [(s['role'], s.get('purge_rc'), (s.get('purged') or {}).get('verdict', '')[:30], s.get('reinstall_rc'), (s.get('reinstalled') or {}).get('verdict', '')[:30]) for s in result.get('steps', [])], [((b['summary'] or {}).get('root'), b['verdict'][:60]) for b in result.get('boots', [])], result.get('error', '')[:200])
    return result


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    wanted = sys.argv[2:] or SUBSETS
    assert all(w in SUBSETS for w in wanted), [w for w in wanted if w not in SUBSETS]
    done = set()
    if (EV / 'results-purge.jsonl').exists():
        done = {json.loads(l)['subset'] for l in (EV / 'results-purge.jsonl').read_text().splitlines() if l}
    todo = [w for w in wanted if w not in done]
    say('phase 3: %d subsets to run, %d already recorded, %d workers' % (len(todo), len(done), workers))
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        outcomes = list(pool.map(one, todo))
    bad = [o for o in outcomes if o.get('install_rc') or o.get('error') or any(s.get('purge_rc') or s.get('reinstall_rc') or not (s.get('purged') or {}).get('verdict', 'PASS').startswith('PASS') or not (s.get('reinstalled') or {}).get('verdict', 'PASS').startswith('PASS') for s in o.get('steps', [])) or any(not b['verdict'].startswith('PASS') for b in o.get('boots', []))]
    say('done: %d subsets, %d with a failure' % (len(outcomes), len(bad)))
    for o in bad:
        say('  ', o['subset'], o.get('error', '')[:160], [b['verdict'][:160] for b in o.get('boots', [])])


if __name__ == '__main__':
    main()
