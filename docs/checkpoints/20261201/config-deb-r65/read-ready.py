from hashlib import sha256
import hmac
import json
from pathlib import Path

state = Path("/var/lib/kura-key-service")
receipts = Path("/var/lib/kura-package-configure")
manifest = Path("/opt/eclipse/kura/libexec/key-backup/manifest.json")
manifest_sha = sha256(manifest.read_bytes()).hexdigest()
secret = (state / "journal.key").read_bytes()
assert len(secret) == 32 and not (state / "maintenance.json").exists()
pairs = []
for ready in sorted(receipts.glob("*/ready.json")):
    configured = ready.with_name("configured.json")
    if not configured.is_file():
        continue
    details = []
    for phase, path in (("ready", ready), ("configured", configured)):
        body = json.loads(path.read_bytes())
        if body.get("manifestSha256") != manifest_sha:
            break
        tag = body.pop("tag")
        assert body["maintenanceId"] == path.parent.name and body["phase"] == phase
        payload = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("ascii")
        assert hmac.compare_digest(tag, hmac.new(secret, b"kura-core-postinst-v1\0" + payload, sha256).hexdigest())
        details.append((body["packageVersion"], body["recovery"]))
    if len(details) == 2 and details[0] == details[1]:
        pairs.append((ready.parent.name, details[0][0]))
assert len(pairs) == 1, pairs
print(f"READY and configured HMAC verified, maintenance={pairs[0][0]} version={pairs[0][1]} manifest={manifest_sha}")
