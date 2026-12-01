import os
import runpy
import socket
import sys
from pathlib import Path

stage = Path("/var/tmp/r70")
module = "/usr/lib/kura-management-agent/runtime_setup.py"
pending = "/var/lib/kura-management-agent-admin/.kura-remote-switch-pending.json"
assert socket.gethostname() == "yofc-r017-resume-r70-20261202"
assert not Path(pending).exists()
operation = (stage/"grant.id").read_text().strip()
initial = (stage/"init.id").read_text().strip()
assert not (stage/"dispatched").exists()
(stage/"dispatched").touch(exist_ok=False)

def after_publication(frame, event, value):
    if frame.f_code.co_filename == module and frame.f_code.co_name == "immutable" and frame.f_locals.get("name") == pending and event == "return":
        assert Path(pending).is_file()
        os._exit(75)
    return after_publication

sys.path.insert(0, str(Path(module).parent))
sys.argv = [module, "authorize-kura-remote-switch", "--request-id", operation, "--initialization-id", initial]
sys.settrace(after_publication)
runpy.run_path(module, run_name="__main__")
raise AssertionError("expected interrupt after durable original intent")
