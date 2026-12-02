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

handover = str(uuid.uuid4())
request = dict(handoverOperationId=handover)
valid = dict(action="prepare", proposal={"sourceDigest": "a"*64, "confirmSeconds": 60, "changes": []})
method = "network.nm.writer.execute"
results = {}
for label, params, expected in (
    ("sourceWithoutLease", dict(request, command={"action": "source"}), "UNSUPPORTED"),
    ("prepareWithoutLease", dict(request, command=valid), "UNSUPPORTED"),
    ("rawDbusRejected", dict(request, command={"action": "CheckpointCreate", "devices": []}), "INVALID_ARGUMENT"),
    ("callerRootRejected", dict(request, command={"action": "source", "statePath": "/tmp/alternate"}), "INVALID_ARGUMENT"),
    ("callerOwnerRejected", dict(request, command={"action": "source"}, owner={"operationId": handover}), "INVALID_ARGUMENT"),
    ("wrongOriginalRejected", dict(request, command={"action": "apply", "operationId": str(uuid.UUID(int=0))}), "INVALID_ARGUMENT"),
):
    result = call(method, params)
    assert result == {"error": expected}, (label, result)
    results[label] = result
print(json.dumps(results, sort_keys=True))
