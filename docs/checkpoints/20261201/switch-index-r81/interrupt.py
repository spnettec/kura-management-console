"""Use the lifecycle test Root/identity factory and the matching ARM64 package payload."""
import json
import os
import signal
import sys
import unittest
from pathlib import Path

sys.path.insert(0, '/r81/packaging')
from test_native_remote_switch import NativeRemoteSwitchTests

for boundary in ('global', 'intent', 'previous', 'incoming', 'ack'):
    case = NativeRemoteSwitchTests('runTest')
    case.setUp()
    try:
        sw = case.switch
        op = case.operation
        targets = {'global':sw.PENDING, 'intent':sw.record(op,'intent.json'),
                   'previous':sw.record(op,'previous.env'), 'incoming':sw.record(op,'incoming.env'),
                   'ack':sw.record(op,'published.json')}
        original = sw.source.immutable
        def trace(frame, event, arg):
            if (event == 'return' and frame.f_code is original.__func__.__code__
                    and frame.f_locals['name'] == targets[boundary]):
                os.kill(os.getpid(), signal.SIGKILL)
            return trace
        child = os.fork()
        if child == 0:
            sys.settrace(trace)
            sw.authorize(op)
            os._exit(11)
        _, exit_status = os.waitpid(child,0)
        assert os.waitstatus_to_exitcode(exit_status) == -signal.SIGKILL
        assert case.setup.path(sw.PENDING).exists()
        before = sw.status(op)
        expected = 'APPLIED' if boundary=='ack' else 'UNKNOWN'
        assert before['state']==expected
        observed = sw.complete(op)
        assert observed['state']=='APPLIED' and observed['requestId']==op
        assert observed['currentReadiness']=='READY' and observed['remoteEnabled'] is False
        assert not case.setup.path(sw.PENDING).exists()
        assert sw.complete(op)==observed
        case.assert_retained()
        print(json.dumps({'boundary':boundary,'requestId':op,'before':before['state'],
                          'after':observed['state'],'readiness':observed['currentReadiness'],
                          'remoteEnabled':observed['remoteEnabled'],'signal':9}),flush=True)
    finally:
        case.doCleanups()
