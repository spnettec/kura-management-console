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

phase = sys.argv[1]
agent = call("agent.status")["result"]
assert agent["agentAvailable"] is True, agent
remote = call("remote.status")["result"]
assert remote["enabled"] is False
read = call("network.nm.inspect")
if phase == "absent":
    assert read == {"error": "UNSUPPORTED"}, read
    print(json.dumps({"agent": agent, "remoteEnabled": False, "inspect": read}, sort_keys=True))
    sys.exit()

interface, persistent_uuid = sys.argv[2:4]
original = read["result"]
assert original["schemaVersion"] == 1 and original["backend"] == "NetworkManager"
assert original["writeEnabled"] is False and len(original["sourceDigest"]) == 64
device, = original["source"]["devices"]
assert device["interface"] == interface and device["managed"] and device["state"] == 100, device
profile = device["activeProfile"]
assert "settings" not in profile and "applied" not in profile, profile

change = {
    "interface": interface,
    "ipv4": {
        "method": "manual",
        "addresses": [{"address": "192.0.2.20", "prefix": 24}],
        "gateway": None, "dns": [], "ignoreAutoDns": True, "ignoreAutoRoutes": True,
    },
}
proposal = {"sourceDigest": original["sourceDigest"], "changes": [change]}
if phase == "external":
    assert profile["uuid"] != persistent_uuid and (profile["flags"] != 0 or profile["unsaved"])
    refused = call("network.nm.preview", proposal)
    assert refused == {"error": "UNSUPPORTED"}, refused
    print(json.dumps({"inspect": original, "preview": refused, "remoteEnabled": False}, indent=2, sort_keys=True))
    sys.exit()
assert profile["uuid"] == persistent_uuid and profile["wiredShape"], profile
assert profile["flags"] == 0 and profile["unsaved"] is False, profile
assert profile["appliedVersion"] > 0 and profile["versionId"] > 0, profile
if phase == "cold":
    previous = json.loads(Path("evidence/live-restored.json").read_text())["inspect"]
    assert original["source"]["identity"]["busId"] != previous["source"]["identity"]["busId"]
    previous_profile = previous["source"]["devices"][0]["activeProfile"]
    assert previous_profile["uuid"] == profile["uuid"]
    assert previous["sourceDigest"] != original["sourceDigest"]
    stale = call("network.nm.preview", {**proposal, "sourceDigest": previous["sourceDigest"]})
    assert stale == {"error": "CONFLICT"}, stale
elif phase == "changed":
    previous = json.loads(Path("evidence/live-before.json").read_text())["inspect"]
    previous_profile = previous["source"]["devices"][0]["activeProfile"]
    assert previous["sourceDigest"] != original["sourceDigest"]
    assert previous_profile["settingsSha256"] != profile["settingsSha256"]
    assert previous_profile["uuid"] == profile["uuid"]
    assert previous_profile["appliedSha256"] == profile["appliedSha256"]
    assert previous_profile["appliedVersion"] == profile["appliedVersion"]
    stale = call("network.nm.preview", {**proposal, "sourceDigest": previous["sourceDigest"]})
    assert stale == {"error": "CONFLICT"}, stale
else:
    assert phase == "live"
    stale = call("network.nm.preview", {**proposal, "sourceDigest": "0" * 64})
    assert stale == {"error": "CONFLICT"}, stale
foreign = call("network.nm.preview", {**proposal, "changes": [{**change, "interface": "unreviewed0"}]})
assert foreign == {"error": "FORBIDDEN"}, foreign
reply = call("network.nm.preview", proposal)
assert "result" in reply, reply
candidate = reply["result"]
assert candidate["schemaVersion"] == 1 and candidate["backend"] == "NetworkManager"
assert candidate["prepared"] is False and candidate["writeEnabled"] is False and candidate["requiresAdoption"] is True
assert len(candidate["candidateDigest"]) == 64
assert candidate["proposal"]["sourceDigest"] == original["sourceDigest"]
preview, = candidate["proposal"]["candidates"]
assert preview["profileUuid"] == persistent_uuid and preview["interface"] == interface
assert preview["appliedVersion"] == profile["appliedVersion"]
assert preview["settingsSha256"] != profile["settingsSha256"]
assert preview["appliedSha256"] != profile["appliedSha256"]
assert call("network.nm.preview", proposal) == reply
write = call("network.nm.prepare", {**proposal, "confirmSeconds": 90})
assert write == {"error": "UNSUPPORTED"}, write
assert read == call("network.nm.inspect")
print(json.dumps({
    "inspect": original, "stalePreview": stale, "foreignPreview": foreign,
    "prepare": write, "candidate": candidate, "sameCandidateRepeat": True,
    "sameOriginalAfterPreview": True, "remoteEnabled": False,
}, indent=2, sort_keys=True))
