import json
import os
from pathlib import Path
import signal
import sys
import time

from docker_maintenance import MaintenanceControl
from installer import verify_installer_payload

verify_installer_payload()
base = Path('/srv/yofc-r203')
control = MaintenanceControl()
mode, maintenance = sys.argv[1:]
record = control.record(maintenance)
assert record['operationId'] == maintenance and record['kind'] == 'MAINTENANCE'
generation = record['oldGeneration']
assert generation['image']['key'] == 'r203-current-arm64'
assert control.docker('info','--format','{{.DockerRootDir}}').strip() == '/var/lib/yofc-r203-docker'
saved = base / 'original-scheduler-identity.json'

if mode == 'stop':
    assert record['phase'] == 'FROZEN'
    assert record.get('stopReceipt') is None
    process = control.runtime_process(generation)
else:
    assert mode == 'continue' and record['phase'] == 'UNKNOWN'
    assert record.get('stopReceipt') is None
    process = json.loads(saved.read_text())
    assert process['bootId'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip()

pid = process['pid']
proc = Path('/proc') / str(pid)
fd = os.pidfd_open(pid, 0)
try:
    start = proc.joinpath('stat').read_text().rpartition(')')[2].split()[19]
    assert start == process['startTime']
    assert proc.joinpath('exe').resolve() == Path('/usr/local/bin/yofc-management-console')
    if mode == 'stop':
        saved.write_text(json.dumps(process, indent=2) + '\n')
        saved.chmod(0o600)
        signal.pidfd_send_signal(fd, signal.SIGSTOP)
        for _ in range(50):
            fields = dict(row.split(':', 1) for row in proc.joinpath('status').read_text().splitlines())
            if fields['State'].strip().startswith('T'):
                break
            time.sleep(0.02)
        assert fields['State'].strip().startswith('T')
    else:
        fields = dict(row.split(':', 1) for row in proc.joinpath('status').read_text().splitlines())
        assert fields['State'].strip().startswith('T')
        pending = int(fields['SigPnd'].strip(), 16) | int(fields['ShdPnd'].strip(), 16)
        assert pending & (1 << (signal.SIGINT - 1))
        signal.pidfd_send_signal(fd, signal.SIGCONT)
    print(json.dumps({
        'mode': mode, 'operationId': maintenance, 'deploymentId': record['deploymentId'],
        'containerId': generation['containerId'], 'process': process,
        'kernelStateBeforeContinueOrAfterStop': fields['State'].strip(),
        'pending': fields['SigPnd'].strip(), 'sharedPending': fields['ShdPnd'].strip(),
        'fixtureSignal': 'SIGSTOP' if mode == 'stop' else 'SIGCONT',
    }, indent=2))
finally:
    os.close(fd)
