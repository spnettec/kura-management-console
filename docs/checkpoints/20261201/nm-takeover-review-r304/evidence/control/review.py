import json, socket, struct, uuid
CONTROL = "/run/kura-management-agent-runtime/control.sock"
def call(method, params=None):
    request = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    payload = json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(60); peer.connect(CONTROL); peer.sendall(struct.pack(">I", len(payload)) + payload)
        with peer.makefile("rb") as stream:
            size, = struct.unpack(">I", stream.read(4)); reply = json.loads(stream.read(size))
    return {k: reply[k] for k in ("result", "error") if k in reply}
for m, p in (("agent.status", {}), ("network.nm.writer.handover", {"action": "review"})):
    print(m, json.dumps(call(m, p))[:700])
