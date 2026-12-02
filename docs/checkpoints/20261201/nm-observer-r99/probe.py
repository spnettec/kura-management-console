"""Run through the shipped Agent socket, or check refusal at the broker socket."""
import json
from pathlib import Path
import socket
import struct
import sys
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

def rejected_direct():
    data = b'{"operation":"inspect"}'
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(8)
        client.connect("/run/kura-management-nm-observer.sock")
        try:
            client.sendall(struct.pack(">I", len(data)) + data)
            assert client.recv(1) == b""
        except (ConnectionResetError, BrokenPipeError):
            pass

phase = sys.argv[1]
if phase == "outsider":
    rejected_direct()
    print(json.dumps({"unauthorizedDirectPeerRejected": True}))
else:
    agent = call("agent.status")["result"]
    assert agent["agentAvailable"] is True
    remote = call("remote.status")["result"]
    assert remote["enabled"] is False
    inspected = call("network.nm.inspect")
    expected = {"absent": "UNSUPPORTED", "blocked": "FORBIDDEN"}.get(phase)
    if expected is not None:
        assert inspected == {"error": expected}, inspected
        print(json.dumps({"agent":agent,"remoteEnabled":remote["enabled"],"inspect":inspected}, sort_keys=True))
        sys.exit()
    assert phase == "review"
    source = inspected["result"]
    assert source["schemaVersion"] == 1 and source["backend"] == "NetworkManager"
    assert source["writeEnabled"] is False and len(source["sourceDigest"]) == 64
    assert len(source["source"]["devices"]) == 1 and source["source"]["devices"][0]["interface"] == "eth0"
    profile = source["source"]["devices"][0]["activeProfile"]
    if profile:
        assert "settings" not in profile and "applied" not in profile
    change = {"interface":"eth0", "ipv4":{"method":"manual","addresses":[{"address":"192.0.2.20","prefix":24}],
              "gateway":None,"dns":[],"ignoreAutoDns":True,"ignoreAutoRoutes":True}}
    assert call("network.nm.inspect", {"path":"/run/admin.sock"}) == {"error":"INVALID_ARGUMENT"}
    stale = call("network.nm.preview", {"sourceDigest":"0"*64,"changes":[change]})
    assert stale == {"error":"CONFLICT"}, stale
    foreign = call("network.nm.preview", {"sourceDigest":source["sourceDigest"],
                   "changes":[{**change,"interface":"unreviewed0"}]})
    assert foreign == {"error":"FORBIDDEN"}, foreign
    received = call("network.nm.preview", {"sourceDigest":source["sourceDigest"],"changes":[change]})
    if "result" in received:
        assert received["result"]["candidateDigest"]
    else:
        assert received == {"error":"UNSUPPORTED"}, received
    write = call("network.nm.prepare",{"sourceDigest":source["sourceDigest"],"confirmSeconds":90,"changes":[change]})
    assert write == {"error":"UNSUPPORTED"}, write
    print(json.dumps(dict(inspect=source, stalePreview=stale, foreignPreview=foreign,
                          preview=received, prepare=write, agent=agent, remoteEnabled=False), sort_keys=True))
