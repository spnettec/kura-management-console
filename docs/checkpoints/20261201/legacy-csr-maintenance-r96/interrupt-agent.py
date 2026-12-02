"""Isolated acceptance probe around the installed Agent entry point."""
import os
import runpy
import signal
import sys
from pathlib import Path

program = '/usr/lib/kura-management-agent/setup.py'
sys.argv[0] = program
lines = Path(program).read_text().splitlines()
first = next(i for i, line in enumerate(lines) if line.strip() == 'def replace_bytes(self, path, value):')
write = first + next(i for i, line in enumerate(lines[first:]) if line.strip() == 'out.write(value)') + 1

def trace(frame, event, arg):
    if (event == 'line' and frame.f_code.co_filename == program and frame.f_code.co_name == 'replace_bytes'
            and frame.f_lineno == write and str(frame.f_locals['path']) == '/etc/kura-management-agent/agent.env'):
        path = Path('/etc/kura-management-agent/.agent.env.transfer-new')
        assert path.is_file() and path.stat().st_size == 0
        os.kill(os.getpid(), signal.SIGKILL)
    return trace

sys.settrace(trace)
runpy.run_path(program,run_name='__main__')
raise RuntimeError('Test interruption point not reached')
