"""Check the installed native writer through the Agent control socket."""
import json
import socket
import struct
import uuid

def call(method, params=None):
    req = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    data = json.dumps(req).encode()
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(14)
        client.connect("/run/kura-management-agent-runtime/control.sock")
        client.sendall(struct.pack(">I", len(data)) + data)
        with client.makefile("rb") as stream:
            size, = struct.unpack(">I", stream.read(4))
            assert 0 < size <= 1024 * 1024
            result = json.loads(stream.read(size))
    assert result["requestId"] == req["requestId"] and result["kind"] == "response"
    return {key: result[key] for key in ("result", "error") if key in result}

review = call("network.nm.writer.review", {"handoverOperationId": str(uuid.uuid4())})
assert review == {"result": {"schemaVersion": 1, "lockVerified": True,
                            "ownership": "ABSENT", "writeEnabled": False}}, review
write = call("network.nm.prepare")
assert write == {"error": "UNSUPPORTED"}, write
print(json.dumps({"writerReview": review, "nativePrepare": write}, sort_keys=True))
