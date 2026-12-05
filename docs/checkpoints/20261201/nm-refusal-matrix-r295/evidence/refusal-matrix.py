"""R295: proposals the delegated writer must refuse without any NetworkManager or kernel effect (owned gateway, formal local broker only)."""
import json, re, subprocess, time, uuid
from pathlib import Path
client = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(client, "commissioning socket", "exec"))
assert Path.cwd() == Path('/srv/yofc-r292/r234')
HANDOVER = Path("operation.id").read_text().strip()
ROOT = Path("/var/lib/kura-management-nm-writer")
assert Path("../root").read_text().strip() == subprocess.check_output(["stat", "-c", "%d:%i", "/"], text=True).strip()
assert Path("../boot.id").read_bytes() == Path("/proc/sys/kernel/random/boot_id").read_bytes()
review = call("network.nm.writer.review", {"handoverOperationId": HANDOVER})
assert review.get("result", {}).get("ownership") == "CURRENT_CORE_VERIFIED", review.get("error")


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def checkpoints():
    return run("busctl", "--system", "get-property", "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager", "org.freedesktop.NetworkManager", "Checkpoints")


def kernel_generation():
    import socket, struct
    with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 12) as s:
        s.bind((0, 0)); s.settimeout(3)
        s.sendto(struct.pack('=IHHII', 20, (10 << 8) | 16, 1, 1, s.getsockname()[0]) + bytes(4), (0, 0)); packet = s.recv(4096)
    length, kind, _, seq, _ = struct.unpack_from('=IHHII', packet); assert kind == (10 << 8) | 15
    offset = 20
    while offset < length:
        size, attribute = struct.unpack_from('=HH', packet, offset)
        if attribute & 0x3fff == 1: return struct.unpack_from('>I', packet, offset + 4)[0]
        offset += (size + 3) & ~3
    raise ValueError('generation')


def request(action, **params):
    return call("network.nm.writer.execute", {"handoverOperationId": HANDOVER, "command": {"action": action, **params}})


def state(label):
    row = {"label": label, "checkpoints": checkpoints(), "generation": kernel_generation(),
           "edit": run("nmcli", "-g", "IP4.ADDRESS", "device", "show", "y289edit"), "transaction": (ROOT / "nm/transaction.json").exists()}
    print(json.dumps(row, sort_keys=True), flush=True); return row


baseline = state("baseline")
assert baseline["checkpoints"] == "ao 0" and not baseline["transaction"] and baseline["edit"] == "203.0.113.3/24"
source = request("source"); assert "result" in source, source
src = source["result"]; digest = src["sourceDigest"]; devices = {d["interface"]: d for d in src["source"]["devices"]}
profile = devices["y289edit"]["activeProfile"]["uuid"]
roles = src["roleObservation"]["roles"]["interfaces"]
lan, = (r["id"] for r in roles if r["ipv4Status"] == "netIPv4StatusEnabledLAN" and r["natEnabled"] is True)
wan, = (r["id"] for r in roles if r["ipv4Status"] == "netIPv4StatusEnabledWAN")
flag = lambda name: run("nmcli", "-g", f"ipv4.{name}", "connection", "show", profile) == "yes"
ip = lambda address: {"method": "manual", "addresses": [{"address": address, "prefix": 24}], "gateway": None, "dns": [],
                      "ignoreAutoDns": flag("ignore-auto-dns"), "ignoreAutoRoutes": flag("ignore-auto-routes"), "wanPriority": None}
nat = lambda lan_, wan_: {"schemaVersion": 2, "pairs": [{"lan": lan_, "wan": wan_}]}
cases = []
REFUSALS = ("FORBIDDEN", "INVALID_ARGUMENT", "CONFLICT", "UNSUPPORTED")
def refused(label, response, code):
    assert response.get("error", "").startswith(code if isinstance(code, tuple) else (code,)) and response["error"].split(":")[0] in REFUSALS, (label, response); cases.append({"case": label, "error": response["error"]}); print(label, "->", response["error"], flush=True)

# 1. NAT matrix that differs from the authoritative Kura roles.
refused("nat-matrix-differs", request("prepare", proposal={"sourceDigest": digest, "confirmSeconds": 90, "nat": nat(wan, lan), "changes": [{"interface": "y289edit", "ipv4": ip("203.0.113.4")}]}), "FORBIDDEN")
# 2. Confirmation window outside the reviewed set.
refused("confirmation-window-unreviewed", request("prepare", proposal={"sourceDigest": digest, "confirmSeconds": 7, "nat": nat(lan, wan), "changes": [{"interface": "y289edit", "ipv4": ip("203.0.113.4")}]}), "INVALID_ARGUMENT")
# 3. Unknown interface.
refused("unknown-interface", request("prepare", proposal={"sourceDigest": digest, "confirmSeconds": 90, "nat": nat(lan, wan), "changes": [{"interface": "y289nosuch", "ipv4": ip("203.0.113.4")}]}), ("INVALID_ARGUMENT", "FORBIDDEN", "NOT_FOUND"))
# 4. Malformed address.
refused("malformed-address", request("prepare", proposal={"sourceDigest": digest, "confirmSeconds": 90, "nat": nat(lan, wan), "changes": [{"interface": "y289edit", "ipv4": ip("203.0.113.999")}]}), ("INVALID_ARGUMENT", "FORBIDDEN", "CONFLICT"))
# 5. Stale source digest.
refused("stale-source-digest", request("prepare", proposal={"sourceDigest": "0" * 64, "confirmSeconds": 90, "nat": nat(lan, wan), "changes": [{"interface": "y289edit", "ipv4": ip("203.0.113.4")}]}), "CONFLICT")
# 6. Actions on a non-existent transaction.
refused("confirm-unknown-transaction", request("confirm", operationId=str(uuid.uuid4()), token="0" * 32), "CONFLICT")
refused("apply-unknown-transaction", request("apply", operationId=str(uuid.uuid4())), "CONFLICT")
after = state("after-refusals")
for key in ("checkpoints", "generation", "edit", "transaction"): assert after[key] == baseline[key], key
Path("refusal-matrix.json").write_text(json.dumps({"baseline": baseline, "after": after, "cases": cases}, indent=2, sort_keys=True) + "\n")
print("REFUSAL-MATRIX", len(cases), "cases refused; checkpoints, nft generation, address and transaction slot unchanged", flush=True)
