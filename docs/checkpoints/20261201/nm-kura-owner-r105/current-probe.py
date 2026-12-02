import json
import socket
import struct
import subprocess
import sys
import uuid

CONTROL = "/run/kura-management-agent-runtime/control.sock"
WRITER = "/run/kura-management-nm-writer.sock"
METHOD = "network.nm.writer.review"
ID = "5a816e7c-c981-4d39-abd3-ea37bb4b4c74"
PARAMS = {"handoverOperationId": ID}

def call(method, params=None):
    request = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    payload = json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(10)
        peer.connect(CONTROL)
        peer.sendall(struct.pack(">I", len(payload)) + payload)
        with peer.makefile("rb") as stream:
            size, = struct.unpack(">I", stream.read(4))
            assert 0 < size < 65536
            reply = json.loads(stream.read(size))
    assert reply["requestId"] == request["requestId"] and reply["kind"] == "response"
    return {key: reply[key] for key in ("result", "error") if key in reply}

from time import sleep
for _ in range(48):
    status = call("agent.status").get("result", {})
    if status.get("agentAvailable") and status.get("kuraAvailable"):
        break
    sleep(2)
assert status["agentAvailable"] and status["kuraAvailable"], status
assert call("remote.status")["result"]["enabled"] is False
params = {"handoverOperationId":"6527398b-98a0-407a-87f3-893c4986d84e"}
attempt = call(METHOD,{**params,"owner":{"operationId":params["handoverOperationId"]}})
assert attempt == {"error":"INVALID_ARGUMENT"},attempt
review = call(METHOD,params)
assert review == {"result":{"schemaVersion":1,"lockVerified":True,"ownership":"ABSENT","writeEnabled":False}},review
assert call("network.nm.prepare", {}) == {"error":"UNSUPPORTED"}
print(json.dumps({"agentAvailable":status["agentAvailable"],"kuraAvailable":status["kuraAvailable"],
                  "remoteEnabled":False,"callerOwnerRejected":attempt,"review":review},sort_keys=True))
