#!/usr/bin/env python3
# R382 diagnosis: the agent after kura-networking is purged from an A+C+N gateway (R376 phase 3: the unit restarts with
# "Error: No such file or directory (os error 2)", although a first install of A+C without N runs). Which file, and
# what else the agent reports. One container, the matrix installer and pins, removed at the end.
import importlib.util
import io
import json
import pathlib
import re
import secrets
import subprocess
import tarfile
import time

here = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('driver', here.parent / 'six-matrix-r376/control/driver-purge.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.EV = here / 'evidence'
sub = 'diag'
folder = m.EV / sub
folder.mkdir(parents=True, exist_ok=True)
record, g, DOCKER = m.record, m.g, m.DOCKER
name = 'yofc-r382-agent-without-networking-20261207'
try:
    create = record(sub, 'create', DOCKER + ['create', '--name', name, '--hostname', name, '--label', 'org.yofc.kura.fixture=r382-agent-without-networking',
                    '--network', 'none', '--cgroupns', 'private', '--cap-add', 'SYS_ADMIN', '--cap-add', 'NET_ADMIN', '--cap-add', 'SYS_PTRACE',
                    '--tmpfs', '/run', '--tmpfs', '/run/lock', '--tmpfs', '/tmp:rw,nosuid,nodev,exec', '--memory', '1900m', '--cpus', '1.5', '-t',
                    '--entrypoint', '/bin/sh', m.IMAGE, '-ec', m.ENTRY], check=False)
    cid = create.stdout.decode().strip()
    assert re.fullmatch(r'[0-9a-f]{64}', cid), create.stderr.decode()[-300:]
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
    record(sub, 'base', g(cid, 'bash', '-ec', 'set -e; systemctl is-active dbus; cat /etc/debian_version; dpkg --print-architecture; stat -c "Root %d:%i" /; test ! -e /opt/eclipse/kura; install -d -m 700 /srv/yofc-r376 /srv/yofc-r376/packages /srv/yofc-r376/empty-sources'), check=False)
    for role, (_, _, source) in m.PINS.items():
        if role in m.ENV.values() or role in ('deps-ssh', 'deps-nft'):
            record(sub, 'stage-' + role, DOCKER + ['cp', str(source), cid + ':/srv/yofc-r376/%s.deb' % role], check=False)
    for f in ('install-subset.sh', 'cycle-one.sh', 'read.py', 'main.sh', 'fw.sh'):
        record(sub, 'stage-' + f, DOCKER + ['cp', str(here.parent / 'six-matrix-r376/control' / f), cid + ':/srv/yofc-r376/' + f], check=False)
    env = ['docker', '--context', 'orbstack', 'exec'] + sum([['-e', '%s_SHA=%s' % (k, m.PINS[v][0])] for k, v in m.ENV.items()], []) + [cid, 'bash', '/srv/yofc-r376/install-subset.sh', 'ACNG']
    ins = record(sub, 'install-acng', env, check=False)
    assert ins.returncode == 0, 'install failed'
    for _ in range(120):
        if subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
            break
        time.sleep(2)
    time.sleep(25)
    record(sub, 'read-with-networking', g(cid, 'python3', '/srv/yofc-r376/read.py', 'with-networking', 'ACNG'), check=False)
    record(sub, 'env-with-networking', g(cid, 'bash', '-ec', 'sed -E "s/^(AGENT_(KEY|CERT|CA)=).*/\\1<path>/" /etc/kura-management-agent-runtime/agent.env; echo ---; systemctl show -p Environment -p EnvironmentFiles -p NRestarts -p ExecMainStatus kura-management-agent-v2'), check=False)
    pu = record(sub, 'purge-networking', g(cid, 'bash', '/srv/yofc-r376/cycle-one.sh', 'ACNG', 'networking', 'purge'), check=False)
    assert pu.returncode == 0, 'purge failed'
    time.sleep(20)
    record(sub, 'unit-after-purge', g(cid, 'bash', '-ec', 'systemctl show -p NRestarts -p ExecMainStatus -p Result -p ActiveState -p SubState kura-management-agent-v2; journalctl -u kura-management-agent-v2 --no-pager -o short-precise | tail -4 | cut -c1-300'), check=False)
    m.cold(cid, True)                                   # the matrix read the agent after a cold boot without Networking
    record(sub, 'unit-after-boot-without-networking', g(cid, 'bash', '-ec', 'systemctl show -p NRestarts -p ExecMainStatus -p Result -p ActiveState -p SubState kura-management-agent-v2; systemctl is-active kura; stat -c "Root %d:%i" /; journalctl -b -u kura-management-agent-v2 --no-pager -o short-precise | tail -14 | cut -c1-300'), check=False)
    record(sub, 'backtrace', g(cid, 'bash', '-c', '''mkdir -p /etc/systemd/system/kura-management-agent-v2.service.d
printf '[Service]\nEnvironment=RUST_BACKTRACE=1 RUST_LIB_BACKTRACE=1\n' > /etc/systemd/system/kura-management-agent-v2.service.d/00-r382-diag.conf
systemctl daemon-reload; systemctl stop kura-management-agent-v2; sleep 1; systemctl start kura-management-agent-v2 || true; sleep 15
journalctl -u kura-management-agent-v2 --no-pager -o cat --since "-25s" | grep -v "^$" | cut -c1-260 | tail -90'''), check=False)
    record(sub, 'paths-after-boot', g(cid, 'bash', '-ec', '''for kv in $(tr -d ' "' < /etc/kura-management-agent-runtime/agent.env | grep -v '^#' | grep '='); do k=${kv%%=*}; v=${kv#*=}; case "$v" in /*) if test -e "$v"; then echo "present $k $v"; else echo "MISSING $k $v"; fi;; *) echo "value $k=$v";; esac; done
echo "--- what the agent's unit and setup name outside their own directories:"
grep -rhoE "/(opt|usr|etc|var|run)/[A-Za-z0-9_./-]+" /usr/lib/kura-management-agent/*.py /usr/lib/systemd/system/kura-management-agent-v2.service 2>/dev/null | sort -u | while read -r path; do if ! test -e "$path"; then echo "absent $path"; fi; done | head -40'''), check=False)
    re_ = record(sub, 'reinstall-networking', g(cid, 'bash', '/srv/yofc-r376/cycle-one.sh', 'ACNG', 'networking', 'reinstall'), check=False)
    if re_.returncode == 0:
        for _ in range(120):
            if subprocess.run(g(cid, 'systemctl', 'is-active', '--quiet', 'kura'), capture_output=True).returncode == 0:
                break
            time.sleep(2)
        time.sleep(25)
        record(sub, 'read-reinstalled', g(cid, 'python3', '/srv/yofc-r376/read.py', 'reinstalled', 'ACNG'), check=False)
        record(sub, 'unit-reinstalled', g(cid, 'bash', '-ec', 'systemctl show -p NRestarts -p ActiveState kura-management-agent-v2'), check=False)
    record(sub, 'park', g(cid, 'systemctl', 'poweroff', '--no-block'), check=False)
    for _ in range(145):
        if subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}}', cid], capture_output=True, text=True).stdout.strip() == 'exited':
            break
        time.sleep(1)
    (folder / 'park.log').write_text(subprocess.run(DOCKER + ['inspect', '-f', '{{.State.Status}} {{.State.ExitCode}} {{json .Mounts}}', cid], capture_output=True, text=True).stdout)
finally:
    if 'cid' in dir():
        subprocess.run(DOCKER + ['rm', '-f', cid], capture_output=True)
        print('removed', cid[:12], flush=True)
print('done')
