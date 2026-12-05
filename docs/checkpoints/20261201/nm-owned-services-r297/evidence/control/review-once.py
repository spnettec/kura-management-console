import json, socket, struct, uuid, sys
CONTROL = "/run/kura-management-agent-runtime/control.sock"
def call(method, params=None):
    req = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    p = json.dumps(req).encode()
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(80); s.connect(CONTROL); s.sendall(struct.pack(">I", len(p)) + p)
        with s.makefile("rb") as f:
            n, = struct.unpack(">I", f.read(4)); r = json.loads(f.read(n))
    return {k: r[k] for k in ("result", "error") if k in r}
print(json.dumps(call("network.nm.writer.handover", {"action": "review"})))
