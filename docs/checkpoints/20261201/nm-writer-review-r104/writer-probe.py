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

mode = sys.argv[1]
if mode == "direct":
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(5)
        peer.connect(WRITER)
        assert peer.recv(1) == b""
    print(json.dumps({"directCaller": "refused"}))
elif mode == "absent":
    response = call(METHOD, PARAMS)
    assert response == {"error":"UNSUPPORTED"}, response
    print(json.dumps(response))
elif mode == "review":
    assert call("remote.status")["result"]["enabled"] is False
    for invalid in ({}, {**PARAMS, "statePath": "/tmp/alternate"}, {"handoverOperationId":str(uuid.UUID(int=0))}):
        response = call(METHOD, invalid)
        assert response == {"error":"INVALID_ARGUMENT"}, response
    response = call(METHOD, PARAMS)
    assert response == {"result":{"schemaVersion":1,"lockVerified":True,"ownership":"ABSENT","writeEnabled":False}}, response
    assert call("network.nm.prepare", {}) == {"error":"UNSUPPORTED"}
    print(json.dumps(response))
elif mode == "contention":
    command = [
        "/usr/sbin/runuser", "-u", "kura-management-agent", "--", "/usr/bin/python3", "-B", "-c",
        'import fcntl, sys; f=open("/var/lib/kura-management-agent-runtime/system-change.lock", "r+b"); fcntl.flock(f, fcntl.LOCK_EX); print("locked", flush=True); sys.stdin.readline()'
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as holder:
        assert holder.stdout.readline().strip() == "locked"
        try:
            result = call(METHOD, PARAMS)
            assert result == {"error":"CONFLICT"}, result
        finally:
            holder.stdin.close()
            assert holder.wait(timeout=5) == 0
    print(json.dumps({"sameLockBusy":result, "afterRelease":call(METHOD, PARAMS)}))
else:
    raise AssertionError(mode)
