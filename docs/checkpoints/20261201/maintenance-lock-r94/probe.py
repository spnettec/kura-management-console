"""Both lock orderings through the paired installer on the new R94 guest."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

installer_dir = Path('/usr/lib/kura-management-console')
sys.path.insert(0, str(installer_dir))
import installer
from agent_maintenance import AgentMaintenance, DIRECTORY, NATIVE_STATE, SYSTEM_CHANGE_LOCK

lock = Path(NATIVE_STATE) / SYSTEM_CHANGE_LOCK
operation = str(uuid.uuid4())
initialization = Path('init.id').read_text().strip()


def cli(action, *args):
    return subprocess.run(['/usr/bin/python3', str(installer_dir / 'installer.py'), action, *args],
                          capture_output=True, text=True, timeout=110)


def read(action, *args):
    result = cli(action, *args)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def file_sha(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOATIME | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


vars_before = read('agent-overview')
assert vars_before['initializationId'] == initialization
assert vars_before['readiness'] == 'READY'
stat_before = lock.stat()
assert stat_before.st_uid == vars_before['nativeUid'] and stat_before.st_gid == vars_before['controlGid']
assert stat_before.st_mode & 0o7777 == 0o600 and stat_before.st_nlink == 1 and stat_before.st_size == 0
setpriv = ['/usr/bin/setpriv', '--reuid', str(stat_before.st_uid), '--regid', str(stat_before.st_gid),
           '--clear-groups', '--bounding-set=-all', '--inh-caps=-all', '--ambient-caps=-all', '--no-new-privs']
probe = """
import fcntl, os, sys
flag = fcntl.LOCK_EX if sys.argv[2] != 'shared' else fcntl.LOCK_SH
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NOFOLLOW)
try:
    fcntl.flock(fd, flag | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(9)
if sys.argv[2] == 'hold':
    print(os.geteuid(), flush=True)
    sys.stdin.read(1)
"""


def competitor(mode):
    return subprocess.run([*setpriv, '/usr/bin/python3', '-c', probe, str(lock), mode],
                          capture_output=True, text=True, timeout=5).returncode


def save(name, value):
    with Path(name).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


args = ['--operation', operation, '--initialization', initialization]
clean = read('agent-maintenance-state')
assert clean['canStop'] and clean['active'] is None
assert clean['review']['remoteEnabled'] is False and clean['review']['executions'] == {}
save('clean.json', clean)
record = Path(DIRECTORY) / 'operations' / (operation + '.json')
assert not record.exists()
data_paths = [Path(NATIVE_STATE) / name for name in ('results.sqlite', 'remote-management.json')]
data_before = {path.name: file_sha(path) for path in data_paths}
with subprocess.Popen([*setpriv, '/usr/bin/python3', '-c', probe, str(lock), 'hold'],
                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as holder:
    assert int(holder.stdout.readline()) == stat_before.st_uid
    busy = read('agent-maintenance-state')
    assert not busy['canStop'] and busy['active'] is None
    assert busy['reviewSha256'] == clean['reviewSha256']
    refused = cli('agent-maintenance-stop', *args, '--review', busy['reviewSha256'])
    assert refused.returncode == 1 and not refused.stdout and not record.exists()
    assert read('agent-overview') == vars_before
    assert read('agent-maintenance-active') is None
    save('writer-first.json', {'operationId': operation, 'nativeUid': stat_before.st_uid,
                               'canStop': busy['canStop'], 'stopExit': refused.returncode,
                               'intentPresent': record.exists(), 'sameServices': True})
    holder.stdin.write('x')
    holder.stdin.flush()
    assert holder.wait(timeout=5) == 0

refreshed = read('agent-maintenance-state')
assert refreshed == clean
before_dispatch = AgentMaintenance.command


def observe_dispatch(controller, action, units):
    assert action == 'stop'
    intent = json.loads(record.read_text())
    assert 'stopReceipt' not in intent
    assert intent['stopIntent']['units'] == units
    assert intent['stopIntent']['systemChangeLock'] == {'device': stat_before.st_dev, 'inode': stat_before.st_ino}
    writers_refused = [competitor('exclusive')]
    readers_admitted = [competitor('shared')]
    result = before_dispatch(controller, action, units)
    writers_refused.append(competitor('exclusive'))
    readers_admitted.append(competitor('shared'))
    assert writers_refused == [9, 9] and readers_admitted == [0, 0]
    assert result
    save('stop-first.json', {'operationId': operation, 'lock': intent['stopIntent']['systemChangeLock'],
                             'nativeWriterExit': writers_refused, 'nativeReaderExit': readers_admitted,
                             'systemdStopReturnedSuccess': result})
    return result


AgentMaintenance.command = observe_dispatch
sys.argv = ['installer.py', 'agent-maintenance-stop', *args, '--review', refreshed['reviewSha256']]
installer.main()
stopped = read('agent-maintenance-status', *args)
assert stopped['operationId'] == operation and stopped['state'] == 'STOPPED' and stopped['currentStopped']
assert competitor('exclusive') == 0
save('stopped.json', stopped)
activation = read('agent-maintenance-activate', *args)
assert activation['operationId'] == operation and activation['state'] == 'ACTIVATED'
assert read('agent-maintenance-status', *args) == activation
data_after = {path.name: file_sha(path) for path in data_paths}
assert data_before == data_after
after = read('agent-overview')
assert after['readiness'] == 'READY' and after['requestId'] == vars_before['requestId']
assert [row['state'] for row in after['services']] == [row['state'] for row in vars_before['services']]
assert competitor('exclusive') == 0
save('activated.json', {'operation': activation, 'overview': after, 'data': data_after})
save('final-journal.json', json.loads(record.read_text()))
