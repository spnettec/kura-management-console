#!/usr/bin/env python3
# R381 host driver, phase 2 again with six successors built from the branch heads (user decision of 2026-12-07 evening:
# all six, not only Networking and Agent): Core = kura 1a23894 (R379), Networking = kura-networking 17e377e (R380),
# Agent = the R335 package of the branch head 23508ca, GWT / Deployment / Wires = the R354 successors of the branch
# heads (which are the release tag commits). Otherwise phase 2 as before: the first install of the release set, every
# package of the subset upgraded in one dpkg run with Kura stopped, readings after the upgrade and after a cold boot.
# A cold boot whose root device number changed is refused on the R374 path; with the R380 Networking the product then
# leaves the gateway closed (closed fallback) until a boot pairs its Root again. Such a boot is counted from the
# reading and its firewall log; the driver then boots again until the device number of the installation boot returns.
#   python3 -B driver-upgrade-b.py [workers] [subset ...]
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
EV = SCENE / 'evidence' / 'phase2b'
EV.mkdir(parents=True, exist_ok=True)
SUCC = {'C': 'core', 'A': 'agent', 'N': 'networking', 'G': 'gwt', 'D': 'deployment', 'W': 'wires'}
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


def root_device(cid):
    return subprocess.run(g(cid, 'stat', '-c', '%d', '/'), capture_output=True, text=True).stdout.strip()


def readings(sub, cid, tag):
    r = record(sub, 'read-' + tag, g(cid, 'python3', '/srv/yofc-r376/read.py', tag, sub), check=False)
    text = r.stdout.decode('utf-8', 'replace') + r.stderr.decode('utf-8', 'replace')
    verdict = re.search(r'^VERDICT (.*)$', text, re.M)
    summary = re.search(r'^R376 (\{.*\})$', text, re.M)
    record(sub, 'main-' + tag, g(cid, 'bash', '/srv/yofc-r376/main.sh', sub), check=False)
    record(sub, 'fw-' + tag, g(cid, 'bash', '/srv/yofc-r376/fw.sh', tag), check=False)
    return {'verdict': verdict.group(1) if verdict else 'NO VERDICT: ' + text[-300:], 'summary': json.loads(summary.group(1)) if summary else None}


def one(sub):
    folder = EV / sub
    folder.mkdir(parents=True, exist_ok=True)
    name = 'yofc-matrix-r381-p2b-%s-20261207' % sub.lower()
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
        for f in ('install-subset.sh', 'upgrade-subset.sh', 'read.py', 'main.sh', 'fw.sh'):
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
            base = (first['summary'] or {}).get('root')
            for role in SUCC:
                if role in sub:
                    record(sub, 'stage-succ-' + role, DOCKER + ['cp', str(successor(role)), cid + ':/srv/yofc-r376/succ-%s.deb' % SUCC[role]], check=False)
            up = record(sub, 'upgrade', g(cid, 'bash', '/srv/yofc-r376/upgrade-subset.sh', sub), check=False)
            result['upgrade_rc'] = up.returncode
            if up.returncode == 0:
                for _ in range(120):
                    if not has_core or subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
                        break
                    time.sleep(2)
                time.sleep(25)
                result['boots'].append(readings(sub, cid, 'upgraded'))
            cold(cid, has_core)
            boot = readings(sub, cid, 'cold-1')
            result['boots'].append(boot)
            extra = 1
            while extra < 3 and has_core and 'N' not in sub and (boot['summary'] or {}).get('root') != base:
                # without Networking nothing depends on the root device number; take the installation boot's one anyway
                extra += 1
                cold(cid, has_core)
                boot = readings(sub, cid, 'cold-%d' % extra)
                result['boots'].append(boot)
            result['root_device_changed'] = (boot['summary'] or {}).get('root') != base
            if has_core and 'N' in sub:
                closed = subprocess.run(g(cid, 'test', '-e', '/var/lib/kura-legacy-firewall/boot-restore/closed-fallback.json'), capture_output=True).returncode == 0
                result['closed_fallback_after_boot'] = closed
                if closed:
                    # R380: this boot was refused and the product left the gateway closed. There is no disposition for
                    # a history of another Root scope; boot again until the device number of the installation boot returns.
                    tries = 0
                    while tries < 6 and root_device(cid) != base:
                        tries += 1
                        cold(cid, has_core)
                    result['boots_to_pair_again'] = tries
                    result['paired_again'] = root_device(cid) == base
                    result['boots'].append(readings(sub, cid, 'cold-paired'))
            if result['upgrade_rc'] == 0:
                result.pop('upgrade_rc')                    # a failed upgrade stays in the record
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
        with open(EV / 'results-upgrade.jsonl', 'a') as f:
            f.write(json.dumps(result, sort_keys=True) + '\n')
    say(sub, 'install', result.get('install_rc'), 'upgrade', result.get('upgrade_rc'), [((b['summary'] or {}).get('root'), b['verdict'][:90]) for b in result.get('boots', [])], result.get('error', '')[:200])
    return result


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    wanted = sys.argv[2:] or SUBSETS
    assert all(w in SUBSETS for w in wanted), [w for w in wanted if w not in SUBSETS]
    done = set()
    if (EV / 'results-upgrade.jsonl').exists():
        done = {json.loads(l)['subset'] for l in (EV / 'results-upgrade.jsonl').read_text().splitlines() if l}
    todo = [w for w in wanted if w not in done]
    say('phase 2b: %d subsets to run, %d already recorded, %d workers' % (len(todo), len(done), workers))
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        outcomes = list(pool.map(one, todo))
    bad = [o for o in outcomes if o.get('install_rc') or o.get('error') or 'upgrade_rc' in o or any(not b['verdict'].startswith('PASS') for b in o.get('boots', []))]
    say('done: %d subsets, %d with a failure' % (len(outcomes), len(bad)))
    for o in bad:
        say('  ', o['subset'], o.get('error', '')[:160], [b['verdict'][:160] for b in o.get('boots', [])])


if __name__ == '__main__':
    main()
