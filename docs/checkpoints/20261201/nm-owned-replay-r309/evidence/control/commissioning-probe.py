import json
import socket
import struct
import uuid

CONTROL = "/run/kura-management-agent-runtime/control.sock"

def call(method, params=None):
    request = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    payload = json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(80)
        peer.connect(CONTROL)
        peer.sendall(struct.pack(">I", len(payload)) + payload)
        with peer.makefile("rb") as stream:
            size, = struct.unpack(">I", stream.read(4))
            assert 0 < size <= 1024 * 1024
            reply = json.loads(stream.read(size))
    assert reply["requestId"] == request["requestId"] and reply["kind"] == "response"
    return {key: reply[key] for key in ("result", "error") if key in reply}

from time import sleep
from pathlib import Path

method = "network.nm.writer.handover"
id = str(uuid.uuid4())
Path("commissioning.id").write_text(id + "\n")
assert call(method, {"action":"original","operationId":str(uuid.UUID(int=0))}) == {"error":"INVALID_ARGUMENT"}
assert call(method, {"action":"review","source":{"role":"caller"}}) == {"error":"INVALID_ARGUMENT"}
assert call("remote.status")["result"]["enabled"] is False
assert call("agent.status")["result"]["kuraAvailable"] is True
observed = call("network.nm.inspect")["result"]
assert observed["backend"] == "NetworkManager" and len(observed["sourceDigest"]) == 64
assert observed["source"]["devices"][0]["interface"] == Path("secondary").read_text().strip()
assert observed["source"]["devices"][0]["activeProfile"] is not None
review = call(method, {"action":"review"})
for _ in range(12):
    if review.get("error") not in ("KURA_UNAVAILABLE", "NOT_FOUND"):
        break
    sleep(2)
    review = call(method, {"action":"review"})
Path("commissioning-review.raw").write_text(json.dumps(review, sort_keys=True)+"\n")
if "result" not in review:
    print(json.dumps({"review":review,"actualKura":True,"actualNetworkManager":True,"operationId":id}, sort_keys=True))
else:
    result = review["result"]
    proof = result["preparationSource"]
    digest = proof["sourceDigest"]
    assert len(digest) == 64 and result["state"] == "UNMANAGED", result
    stale = call(method, {"action":"prepare","operationId":id,"sourceDigest":"0"*64})
    assert stale == {"error":"CONFLICT"} and not Path("/var/lib/kura-management-nm-writer/nm-template").exists(), stale
    prepared = call(method, {"action":"prepare","operationId":id,"sourceDigest":digest})
    Path("commissioning-prepare.raw").write_text(json.dumps(prepared, sort_keys=True)+"\n")
    again = call(method, {"action":"original","operationId":id})
    Path("commissioning-original.raw").write_text(json.dumps(again, sort_keys=True)+"\n")
    print(json.dumps({"review":"UNMANAGED","sourceDigest":digest,"staleRejected":stale,
        "prepareState":prepared.get("result",{}).get("state"),"prepareError":prepared.get("error"),
        "originalState":again.get("result",{}).get("state"),"originalError":again.get("error"),
        "operationId":id}, sort_keys=True))
