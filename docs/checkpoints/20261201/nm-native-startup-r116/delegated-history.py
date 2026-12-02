"""Verify historical records, archive the already recovered operation once."""
import hashlib
from pathlib import Path

source = Path("delegated-live.py").read_text().split("assert PRIMARY != SECONDARY and ROOT.is_dir()")[0]
exec(compile(source, "typed writer helpers", "exec"))
profile_uuid = output("nmcli", "-g", "connection.uuid", "connection", "show", PROFILE)
verify("192.0.2.13", 0)

def record(path, uid):
    stat = path.stat()
    assert path.is_file() and not path.is_symlink() and stat.st_uid == uid and stat.st_nlink == 1
    assert stat.st_mode & 0o777 == 0o600
    buf = path.read_bytes()
    return json.loads(buf), hashlib.sha256(buf).hexdigest()

def verify_pair(operation, expected, journalfile, receiptfile, intentfile):
    journal, journal_sha = record(journalfile, 0)
    receipt, receipt_sha = record(receiptfile, 0)
    _, intent_sha = record(intentfile, 0)
    assert journal["operationId"] == receipt["operationId"] == operation
    assert journal["state"] == receipt["state"] == expected
    assert journal["terminalReceiptSha256"] == receipt_sha
    assert journal["intentSha256"] == receipt["intentSha256"] == intent_sha
    binding = journal["delegationBinding"]
    assert binding["operationId"] == HANDOVER
    print(json.dumps({"operationId": operation, "state": expected, "receiptSha256": receipt_sha,
                      "intentSha256": intent_sha, "journalSha256": journal_sha, "handover": binding},
                     sort_keys=True), flush=True)
    return binding

history = ROOT / "nm/history"
assert history.is_dir()
operations = []
for prefix, expected in (("restore", "ROLLED_BACK"), ("retain", "COMMITTED"), ("expiry", "ROLLED_BACK")):
    op = json.loads(Path(f"broker-{prefix}-prepare.raw").read_text())["result"]["operationId"]
    operations.append((op, expected))
assert len({op for op, _ in operations}) == 3

expiry = operations[-1][0]
recover_reply = json.loads(Path("broker-expiry-recover.raw").read_text())["result"]
assert recover_reply == {"state": "ROLLED_BACK", "action": "expired-rollback"}
print("Original recovery reply verified", recover_reply, flush=True)
live = ROOT / "nm/transaction.json"
assert hashlib.sha256(live.read_bytes()).hexdigest() == "12589106beebc58dbcc8980fceb3cc049b307c3580acd76d8bdf6543e94bbcc4"
before = verify_pair(expiry, "ROLLED_BACK", live, ROOT / f"nm/receipts/{expiry}.json", ROOT / f"nm/intents/{expiry}.json")
archived = writer("expiry-archive", "archive", operationId=expiry)
assert archived == {"archived": expiry}
assert not live.exists()
for operation, expected in operations:
    names = [history / f"{operation}.{kind}.json" for kind in ("journal", "receipt", "intent")]
    assert verify_pair(operation, expected, *names) == before
verify("192.0.2.13", 0)
