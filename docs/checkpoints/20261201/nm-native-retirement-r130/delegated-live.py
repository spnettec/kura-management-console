"""Use the installed Agent's typed writer for the isolated secondary interface."""
import json
import re
import socket
import struct
import subprocess
import uuid
from pathlib import Path

HANDOVER = Path("operation.id").read_text().strip()
ROOT = Path("/var/lib/kura-management-nm-writer")
SECONDARY = Path("secondary").read_text().strip()
PRIMARY = Path("primary").read_text().strip()
PROFILE = "r130-paired-source"

def local(method, params):
    request = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    payload = json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(65)
        client.connect("/run/kura-management-agent-runtime/control.sock")
        client.sendall(struct.pack(">I", len(payload)) + payload)
        with client.makefile("rb") as response:
            size, = struct.unpack(">I", response.read(4))
            assert 0 < size <= 1024 * 1024
            reply = json.loads(response.read(size))
    assert reply["requestId"] == request["requestId"] and reply["kind"] == "response"
    return {key: reply[key] for key in ("result", "error") if key in reply}

def writer(label, action, **params):
    result = local("network.nm.writer.execute", {
        "handoverOperationId": HANDOVER, "command": {"action": action, **params},
    })
    Path(f"broker-{label}.raw").write_text(json.dumps(result) + "\n")
    assert "result" in result, (label, result.get("error"))
    value = result["result"]
    summary = {key: value[key] for key in ("state","operationId","writeEnabled","candidateDigest","sourceDigest") if key in value}
    print(label, json.dumps(summary, sort_keys=True), flush=True)
    return value

def output(*args):
    return subprocess.check_output(args, text=True).strip()

def primary_unchanged():
    actual = subprocess.check_output(["ip","-j","route","show","dev",PRIMARY])
    assert actual == Path("evidence/primary-pre-config.json").read_bytes()

def verify(address, checkpoints):
    primary_unchanged()
    assert output("nmcli","-g","connection.uuid","connection","show",PROFILE) == profile_uuid
    assert output("nmcli","-g","ipv4.addresses","connection","show",PROFILE) == address + "/24"
    assert output("nmcli","-g","IP4.ADDRESS","device","show",SECONDARY) == address + "/24"
    actual = output("busctl","--system","get-property","org.freedesktop.NetworkManager",
                    "/org/freedesktop/NetworkManager","org.freedesktop.NetworkManager","Checkpoints")
    assert actual.startswith(f"ao {checkpoints} ") if checkpoints else actual == "ao 0", actual
    print("Physical", address, "profile", profile_uuid, "checkpoints", checkpoints, flush=True)

def trial(label, address, settle, expected, final_address):
    source = writer(label+"-source","source")
    digest = source["sourceDigest"]
    assert re.fullmatch("[0-9a-f]{64}",digest)
    prepared = writer(label+"-prepare","prepare",proposal={
        "sourceDigest": digest, "confirmSeconds": 90,
        "changes":[{"interface": SECONDARY, "ipv4":{"method":"manual",
          "addresses":[{"address":address,"prefix":24}],"gateway":None,"dns":[],
          "ignoreAutoDns":True,"ignoreAutoRoutes":True,"wanPriority":None}}],
    })
    assert prepared["state"] == "PREPARED" and prepared["writeEnabled"]
    identity, token = prepared["operationId"], prepared["token"]
    uuid.UUID(identity)
    assert re.fullmatch("[0-9a-f]{32}", token)
    applied = writer(label+"-apply","apply",operationId=identity)
    assert applied["state"] == "WAIT_CONFIRM"
    verify(address, 1)
    settled = writer(label+"-"+settle,settle,operationId=identity,token=token)
    assert settled["state"] == expected
    verify(final_address, 0)
    writer(label+"-archive","archive",operationId=identity)

assert PRIMARY != SECONDARY and ROOT.is_dir()
review = local("network.nm.writer.review", {"handoverOperationId":HANDOVER})
assert review.get("result",{}).get("ownership") == "CURRENT_CORE_VERIFIED"
profile_uuid = output("nmcli","-g","connection.uuid","connection","show",PROFILE)
verify("192.0.2.10",0)
trial("restore","192.0.2.12","rollback","ROLLED_BACK","192.0.2.10")
trial("retain","192.0.2.13","confirm","COMMITTED","192.0.2.13")
