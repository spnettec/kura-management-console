"""Test-only SIGKILL at the return from real durable CA publication."""
import os, runpy, signal, sys
program='/usr/lib/kura-management-agent/setup.py'
sys.argv=[program,'import-local-bundle','--expected-sha256',sys.argv[1]]
def trace(frame,event,arg):
    if (event=='return' and frame.f_code.co_filename==program and frame.f_code.co_name=='put_durable'
            and str(frame.f_locals.get('path'))=='/etc/kura-management-agent/ca.pem'):
        os.kill(os.getpid(),signal.SIGKILL)
    return trace
sys.settrace(trace)
runpy.run_path(program,run_name='__main__')
raise RuntimeError('Test interruption point not reached')
