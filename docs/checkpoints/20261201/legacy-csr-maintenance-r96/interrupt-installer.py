"""Use the installed host controller with one instrumented Agent dispatch."""
import runpy
import subprocess
import sys

assert len(sys.argv) == 2
program = '/usr/lib/kura-management-console/installer.py'
original = subprocess.run

def intercept(args, **kwargs):
    if list(args[:2]) == ['/usr/sbin/kura-agent-setup','activate-pending-certificate']:
        args = ['/usr/bin/python3','-I','/var/tmp/r96/interrupt-agent.py',*args[1:]]
    return original(args, **kwargs)

sys.path.insert(0,'/usr/lib/kura-management-console')
subprocess.run = intercept
sys.argv = [program,'agent-legacy-activate','--operation',sys.argv[1]]
runpy.run_path(program,run_name='__main__')
