"""Confirm read-only observations and recover exactly one expired NM checkpoint."""
from pathlib import Path
from time import monotonic, sleep

source = Path("delegated-live.py").read_text().split("assert PRIMARY != SECONDARY and ROOT.is_dir()")[0]
exec(compile(source, "typed writer helpers", "exec"))

assert PRIMARY != SECONDARY and ROOT.is_dir()
review = local("network.nm.writer.review", {"handoverOperationId": HANDOVER})
assert review.get("result", {}).get("ownership") == "CURRENT_CORE_VERIFIED"
profile_uuid = output("nmcli", "-g", "connection.uuid", "connection", "show", PROFILE)
verify("192.0.2.13", 0)
base = writer("expiry-source", "source")
prepared = writer("expiry-prepare", "prepare", proposal={
    "sourceDigest": base["sourceDigest"], "confirmSeconds": 30,
    "changes": [{"interface": SECONDARY, "ipv4": {"method": "manual",
        "addresses": [{"address": "192.0.2.14", "prefix": 24}], "gateway": None, "dns": [],
        "ignoreAutoDns": True, "ignoreAutoRoutes": True, "wanPriority": None}}],
})
assert prepared["state"] == "PREPARED" and prepared["writeEnabled"]
operation = prepared["operationId"]
applied = writer("expiry-apply", "apply", operationId=operation)
assert applied["state"] == "WAIT_CONFIRM"
verify("192.0.2.14", 1)
wrong = local("network.nm.writer.execute", {"handoverOperationId": HANDOVER, "command": {
    "action": "recover", "operationId": str(uuid.uuid4()),
}})
assert wrong == {"error": "CONFLICT"}, wrong
print("Different transaction recovery refused before expiry", flush=True)
limit = monotonic() + 48
while monotonic() < limit:
    state = output("busctl", "--system", "get-property", "org.freedesktop.NetworkManager",
                   "/org/freedesktop/NetworkManager", "org.freedesktop.NetworkManager", "Checkpoints")
    if state == "ao 0":
        break
    sleep(1)
else:
    raise AssertionError("NetworkManager automatic checkpoint expiry was not observed")
verify("192.0.2.13", 0)
settled = writer("expiry-recover", "recover", operationId=operation)
assert settled["state"] == "ROLLED_BACK" and settled["operationId"] == operation
verify("192.0.2.13", 0)
writer("expiry-archive", "archive", operationId=operation)
