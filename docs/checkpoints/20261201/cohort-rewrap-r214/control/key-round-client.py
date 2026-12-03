#!/usr/bin/env python3
"""Exercise the installed local-admin sender on a disposable Kura Root."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import uuid


FIXTURE = Path("/srv/yofc-r214")
CREDENTIALS = Path("/etc/kura/credentials")
KEY = CREDENTIALS / "kura_encryption_key"
RING = CREDENTIALS / "kura_encryption_keyring"
STATE = FIXTURE / "rotation.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def store(name, value):
    with (FIXTURE / name).open("x") as stream:
        json.dump(value, stream, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(FIXTURE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def source():
    return {"keySha256": sha(KEY), "ringSha256": sha(RING) if RING.exists() else None}


def rpc(protocol, action, **fields):
    request = dict(schema=1, action=action, **fields)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(30)
        client.connect(protocol.SOCKET)
        assert protocol.peer(client)[1] == 0
        protocol.send_frame(client, request)
        client.shutdown(socket.SHUT_WR)
        result = protocol.decode(protocol.read_frame(client))
        assert client.recv(1) == b""
    if "error" in result:
        print(json.dumps({"action": action, "operationId": fields.get("operationId"),
                          "admissionId": fields.get("admissionId"), "error": result["error"]}), flush=True)
        raise SystemExit(2)
    return result


def dispatch(protocol, tag, action, operation_id, **values):
    identity = str(uuid.uuid4())
    realm = rpc(protocol, "gwt-sender-namespace")["namespaceSha256"]
    request = dict(schema=1, action=action, operationId=operation_id, **values)
    envelope = dict(admissionId=identity, source="local-admin", namespaceSha256=realm, request=request)
    store(tag + "-admission.json", {"admissionId": identity, "operationId": operation_id,
                                     "namespaceSha256": realm, "action": action})
    reserved = rpc(protocol, "sender-reserve", **envelope)
    assert reserved["state"] == "RESERVED" and reserved["newlyReserved"] is True
    result = rpc(protocol, "sender-command", **envelope)
    assert result["operationId"] == operation_id and result["state"] == "SUCCEEDED"
    summary = {key: value for key, value in result.items() if key != "backup"}
    store(tag + "-result.json", summary)
    print(json.dumps(summary, sort_keys=True), flush=True)
    return result


def prepare(protocol):
    assert not STATE.exists()
    first_source = source()
    password = "Disposable-Kura-Fixture!" + secrets.token_urlsafe(32)
    ids = {name: str(uuid.uuid4()) for name in ("prepare", "verify", "publish", "start", "backup")}
    store(STATE.name, {"source": first_source, "ids": ids, "passphrase": password})
    proposed = dispatch(protocol, "prepare", "generation-prepare", ids["prepare"],
                        passphrase=password, expectedSource=first_source)
    archive = proposed["backup"]
    store("proposed-encrypted-backup.json", archive)
    ring = proposed["generation"]["ringSha256"]
    assert len(proposed["generation"]["keySha256s"]) == (2 if first_source["ringSha256"] is None else 3)
    uploaded = json.loads((FIXTURE / "proposed-encrypted-backup.json").read_text())
    dispatch(protocol, "verify", "generation-backup-verify", ids["verify"],
             preparationId=ids["prepare"], expectedRingSha256=ring, backup=uploaded, passphrase=password)
    plan = rpc(protocol, "generation-publication-plan", preparationId=ids["prepare"],
               verificationId=ids["verify"], expectedRingSha256=ring)
    assert plan["state"] == "PUBLICATION_PLAN"
    assert source() == first_source
    store("publication-plan.json", plan)
    print(json.dumps(plan, sort_keys=True), flush=True)


def publish(protocol):
    evidence = json.loads(STATE.read_text())
    plan = json.loads((FIXTURE / "publication-plan.json").read_text())
    assert source() == evidence["source"]
    ids = evidence["ids"]
    publication = dispatch(protocol, "publish", "generation-publish", ids["publish"],
                           preparationId=ids["prepare"], verificationId=ids["verify"],
                           expectedRingSha256=plan["ringSha256"], expectedCohortSha256=plan["cohortSha256"])
    assert publication["coreStopped"] and publication["requiresExplicitStart"]
    pid = subprocess.check_output(["systemctl", "show", "-p", "MainPID", "--value", "kura.service"], text=True)
    assert pid.strip() == "0"
    current = source()
    assert current == {"keySha256": publication["activeKeySha256"], "ringSha256": publication["ringSha256"]}
    encryption_backup = dispatch(protocol, "backup", "generation-backup-create", ids["backup"],
                                 passphrase=evidence["passphrase"])
    store("published-encrypted-backup.json", encryption_backup["backup"])


def start(protocol):
    state = json.loads(STATE.read_text())
    publication = json.loads((FIXTURE / "publish-result.json").read_text())
    assert publication["operationId"] == state["ids"]["publish"]
    result = dispatch(protocol, "start", "generation-core-start", state["ids"]["start"],
                      publicationId=publication["operationId"], expectedRingSha256=publication["ringSha256"],
                      expectedCohortSha256=publication["cohortSha256"])
    assert result["scope"] == "SYSTEMD_JOB_ACCEPTED"


def restore(protocol):
    state = json.loads(STATE.read_text())
    archive = json.loads((FIXTURE / "published-encrypted-backup.json").read_text())
    publish_result = json.loads((FIXTURE / "publish-result.json").read_text())
    expected = {"keySha256": publish_result["activeKeySha256"], "ringSha256": publish_result["ringSha256"]}
    assert source() == expected
    for property_name, value in {"MainPID": "0", "ActiveState": "inactive"}.items():
        actual = subprocess.check_output(["systemctl", "show", "-p", property_name, "--value", "kura.service"], text=True)
        assert actual.strip() == value
    inspect = rpc(protocol, "generation-backup-inspect", backup=archive, passphrase=state["passphrase"])
    assert inspect["matchesRetainedReceipt"] and inspect["restoreSupported"]
    assertions = {name: sha(CREDENTIALS / name) for name in ("provisioned.json", "key-generations.json")}
    preserved = FIXTURE / "original-test-material"
    preserved.mkdir(mode=0o700)
    assert preserved.stat().st_dev == CREDENTIALS.stat().st_dev
    identity = str(uuid.uuid4())
    store("restore-planned.json", {"operationId": identity, "receiptDigests": assertions, "materialDigests": expected})
    for path in (KEY, RING):
        info = path.lstat()
        assert info.st_uid == 0 and info.st_nlink == 1 and (info.st_mode & 0o777) == 0o400
        path.rename(preserved / path.name)
    for directory in (CREDENTIALS, preserved):
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    assert not KEY.exists() and not RING.exists()
    missing = rpc(protocol, "generation-backup-inspect", backup=archive, passphrase=state["passphrase"])
    assert missing["matchesRetainedReceipt"] and missing["restoreAllowed"]
    assert not missing["activeKeyReady"] and not missing["keyringReady"]
    result = dispatch(protocol, "restore", "generation-restore", identity, passphrase=state["passphrase"],
                      backup=archive, expectedRingSha256=expected["ringSha256"])
    current = source()
    assert current == expected
    assert all(sha(CREDENTIALS / name) == digest for name, digest in assertions.items())
    assert sha(preserved / KEY.name) == current["keySha256"] and sha(preserved / RING.name) == current["ringSha256"]
    original = rpc(protocol, "operation-read", operationId=identity)
    assert original["state"] == "SUCCEEDED"
    print(json.dumps({"digests": current, "receiptDigests": assertions, "bothOriginalsRetained": True,
                      "receipt": result, "readOriginalState": original["state"]}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("prepare", "publish", "start", "restore"))
    args = parser.parse_args()
    os.umask(0o077)
    root = Path("/").stat()
    assert os.geteuid() == 0 and f"{root.st_dev}:{root.st_ino}" == (FIXTURE / "root").read_text().strip()
    assert sha(Path("/etc/machine-id")) == (FIXTURE / "machine.sha256").read_text().split()[0]
    sys.path.insert(0, "/opt/eclipse/kura/bin")
    import kura_key_service as protocol
    {"prepare": prepare, "publish": publish, "start": start, "restore": restore}[args.stage](protocol)


if __name__ == "__main__":
    main()
