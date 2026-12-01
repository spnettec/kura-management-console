import json
import socket
import struct
import sys
import time
import uuid
from pathlib import Path

def read(method):
    request_id = str(uuid.uuid4())
    request = json.dumps(dict(version=1, kind="request", requestId=request_id, method=method)).encode()
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(4)
        client.connect("/run/kura-management-agent-runtime/control.sock")
        client.sendall(struct.pack(">I", len(request)) + request)
        with client.makefile("rb") as stream:
            size, = struct.unpack(">I", stream.read(4))
            assert 0 < size <= 65536
            response = json.loads(stream.read(size))
    assert response["requestId"] == request_id and response["kind"] == "response" and "error" not in response
    return response["result"]

expected = sys.argv[1] == "connected"
for attempt in range(60):
    state = read("agent.status")
    if state["kuraAvailable"] == expected:
        break
    time.sleep(1)
assert state["kuraAvailable"] == expected and state["agentAvailable"] is True
remote = read("remote.status")
assert remote["enabled"] is False and remote["bound"] is False and remote["connectionState"] == "UNBOUND"
assert remote["revision"] == Path("/opt/eclipse/kura/data/r69-settled/remote-revision").read_text()
print(json.dumps(dict(kuraAvailable=expected, agentAvailable=True, enabled=False, bound=False,
                      connectionState=remote["connectionState"], revision=remote["revision"])))
