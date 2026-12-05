"""R292 follow-up: the taken-over VLAN checkpoint expires naturally and the original transaction settles expired-rollback (R223 sequence)."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))

assert Path.cwd() == Path('/srv/yofc-r292/r234')
HANDOVER = Path("operation.id").read_text().strip()
ROOT = Path("/var/lib/kura-management-nm-writer")
assert Path("../root").read_text().strip() == subprocess.check_output(["stat", "-c", "%d:%i", "/"], text=True).strip()
assert Path("../boot.id").read_bytes() == Path("/proc/sys/kernel/random/boot_id").read_bytes()
review = call("network.nm.writer.review", {"handoverOperationId": HANDOVER})
assert review.get("result", {}).get("ownership") == "CURRENT_CORE_VERIFIED", review.get("error")
interface = "y289edit"


def request(action, params=None):
    return call("network.nm.writer.execute", {"handoverOperationId": HANDOVER, "command": {"action": action, **(params or {})}})


def execute(action, **params):
    result = request(action, params)
    with Path(f"expiry-{time.strftime('%H%M%S')}-{action}.raw").open("x") as log:
        log.write(json.dumps(result) + "\n")
    assert "result" in result, (action, result.get("error"))
    reply = result["result"]
    print(action, {key: reply[key] for key in ("state", "operationId", "sourceDigest", "candidateDigest", "action") if key in reply}, flush=True)
    return reply


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def fields():
    return (run("nmcli", "-g", "ipv4.addresses", "connection", "show", profile), run("nmcli", "-g", "IP4.ADDRESS", "device", "show", interface))


def arping(address):
    print(run("ip", "netns", "exec", "r292-v4", "busybox", "arping", "-c", "1", "-w", "3", "-I", "edit238", address).splitlines()[1], flush=True)


def checkpoints():
    return run("busctl", "--system", "get-property", "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager", "org.freedesktop.NetworkManager", "Checkpoints")


source = execute("source")
device, = (d for d in source["source"]["devices"] if d["interface"] == interface)
profile = device["activeProfile"]["uuid"]
assert profile == Path("../edit.uuid").read_text().strip() and device["activeProfile"]["connectionType"] == "vlan"
assert re.fullmatch(r"[a-f0-9]{64}", source["sourceDigest"])
assert fields() == ("203.0.113.3/24", "203.0.113.3/24") and checkpoints() == "ao 0"
arping("203.0.113.3")
flag = lambda name: run("nmcli", "-g", f"ipv4.{name}", "connection", "show", profile) == "yes"
roles = source["roleObservation"]["roles"]["interfaces"]
lan, = (r["id"] for r in roles if r["ipv4Status"] == "netIPv4StatusEnabledLAN" and r["natEnabled"] is True)
wan, = (r["id"] for r in roles if r["ipv4Status"] == "netIPv4StatusEnabledWAN")
matrix = {"schemaVersion": 2, "pairs": [{"lan": lan, "wan": wan}]}
print("Authoritative NAT pair", lan, wan, flush=True)
prepared = execute("prepare", proposal={
    "sourceDigest": source["sourceDigest"], "confirmSeconds": 45, "nat": matrix,
    "changes": [{"interface": interface, "ipv4": {"method": "manual", "addresses": [{"address": "203.0.113.4", "prefix": 24}], "gateway": None, "dns": [],
                "ignoreAutoDns": flag("ignore-auto-dns"), "ignoreAutoRoutes": flag("ignore-auto-routes"), "wanPriority": None}}],
})
assert prepared["state"] == "PREPARED" and prepared["writeEnabled"]
identity = str(uuid.UUID(prepared["operationId"]))
with Path("expiry.id").open("a") as op:
    op.write(identity + "\n")
applied = execute("apply", operationId=identity)
assert applied["state"] == "WAIT_CONFIRM" and applied["operationId"] == identity
attached = checkpoints()
assert attached.startswith("ao 1 "), attached
print("Own checkpoint", attached, "operation", identity, flush=True)
assert fields() == ("203.0.113.4/24", "203.0.113.4/24"); arping("203.0.113.4")
wrong = request("recover", {"operationId": str(uuid.uuid4())})
assert wrong == {"error": "CONFLICT"}, wrong
assert checkpoints() == attached
print("Wrong original transaction rejected, same checkpoint retained", flush=True)
began = time.monotonic()
while checkpoints() == attached and time.monotonic() - began < 75:
    time.sleep(0.5)
assert checkpoints() == "ao 0"
current = json.loads((ROOT / "nm/transaction.json").read_text())
assert current["operationId"] == identity and current["state"] == "WAIT_CONFIRM"
print(f"NetworkManager released checkpoint before any recovery call, wait={time.monotonic() - began:.2f}s", flush=True)
assert fields() == ("203.0.113.3/24", "203.0.113.3/24"); arping("203.0.113.3")
assert execute("recover", operationId=identity) == {"state": "ROLLED_BACK", "action": "expired-rollback"}
assert checkpoints() == "ao 0" and fields() == ("203.0.113.3/24", "203.0.113.3/24")
execute("archive", operationId=identity)
assert run("nmcli", "-g", "GENERAL.CON-UUID", "device", "show", interface) == profile
assert call("network.nm.writer.review", {"handoverOperationId": HANDOVER}).get("result", {}).get("ownership") == "CURRENT_CORE_VERIFIED"
print("Expired original transaction settled and archived; confirmed address and profile retained", identity, flush=True)
