"""Pause the dedicated gateway process at its own enrollment intent publication."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import struct
import sys
import time

pid = int(sys.argv[1])
request = sys.argv[2]
assert len(request) == 36
root = Path('/var/lib/kura-management-agent-runtime')
marker = root/'identity-enrollment-pending.json'
completed = root/'enrollment'/'identity.json'
assert os.readlink(f'/proc/{pid}/exe') == '/usr/bin/yofc-management-agent'
assert not marker.exists() and not completed.exists()
proc = os.pidfd_open(pid)
libc = ctypes.CDLL(None, use_errno=True)
watch = libc.inotify_init1(os.O_CLOEXEC)
assert watch >= 0
assert libc.inotify_add_watch(watch, os.fsencode(root), 0x100) >= 0
print('READY', flush=True)
stop_at = time.monotonic() + 48
while time.monotonic() < stop_at:
    if not select.select([watch], [], [], stop_at-time.monotonic())[0]:
        break
    data = os.read(watch, 65536)
    offset = 0
    while offset < len(data):
        wd, mask, cookie, size = struct.unpack_from('iIII', data, offset)
        name = data[offset+16:offset+16+size].split(b'\0',1)[0]
        offset += 16 + size
        if name != b'identity-enrollment-pending.json' or not mask & 0x100:
            continue
        while marker.exists() and marker.stat().st_nlink != 1:
            pass
        signal.pidfd_send_signal(proc, signal.SIGSTOP)
        try:
            for attempt in range(500):
                task = Path(f'/proc/{pid}/status').read_text()
                if next(line for line in task.splitlines() if line.startswith('State:')).split()[1] in ('T','t'):
                    break
                time.sleep(0.001)
            else:
                raise RuntimeError('Original process did not stop')
            raw = marker.read_bytes()
            row = json.loads(raw)
            assert row['requestId']==request and row['bindingGeneration']==1
            print(json.dumps(dict(originalPid=pid, requestId=request, candidateId=row['candidateId'],
                journalSha256=hashlib.sha256(raw).hexdigest(), pointerPresent=completed.exists(),
                clientCertificateSha256=row['material']['clientCertificateSha256'])),flush=True)
            signal.pidfd_send_signal(proc, signal.SIGKILL)
            sys.exit(0)
        except (OSError, ValueError, KeyError, AssertionError, RuntimeError):
            signal.pidfd_send_signal(proc, signal.SIGCONT)
            raise
raise SystemExit('Original publication not observed')
