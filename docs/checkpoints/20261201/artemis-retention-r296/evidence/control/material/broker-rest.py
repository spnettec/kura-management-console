from pathlib import Path
import base64
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time

os.umask(0o077)
phase, = sys.argv[1:]
assert phase in {"seed", "repair-path", "read-seeded", "missing", "restored"}
home = Path("/srv/yofc-r296/material")
identity = (home / "identity.txt").read_text().splitlines()
current_root = Path("/").stat()
assert f"{current_root.st_dev}:{current_root.st_ino}" == identity[0]
assert hashlib.sha256(Path("/etc/machine-id").read_bytes()).hexdigest() == identity[1]
assert socket.gethostname() == "yofc-artemis-retention-r296-20261205"
boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
assert (boot != identity[2]) == (phase == "restored")
assert not (home / f"{phase}.facts.json").exists()

def run(*args, data=None):
    return subprocess.check_output(args, input=data, stderr=subprocess.DEVNULL, timeout=10)

def systemd(field):
    return run("systemctl", "show", "-p", field, "--value", "kura.service").decode().strip()

def main_identity():
    pid = int(systemd("MainPID"))
    proc = Path(f"/proc/{pid}")
    assert pid > 1 and systemd("ActiveState") == "active" and systemd("User") == "kurad"
    assert (proc / "exe").resolve(strict=True) == Path("/usr/lib/jvm/java-21-openjdk-arm64/bin/java")
    assert (proc / "fd/9").readlink() == Path("/run/kura-key-service/writers/lease.lock")
    status = dict(line.split(":", 1) for line in (proc / "status").read_text().splitlines())
    assert status["CapEff"].strip() == "0000000000000400" and status["NoNewPrivs"].strip() == "1"
    return {"pid": pid, "invocation": systemd("InvocationID"), "uid": status["Uid"].split()[0],
            "effectiveCapabilities": status["CapEff"].strip(), "noNewPrivs": 1, "writerFd": 9}

def readiness():
    for _ in range(55):
        try:
            main = main_identity()
            hello = run("openssl", "s_client", "-connect", "127.0.0.1:443", data=b"")
            cert = re.search(rb"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", hello, re.S)
            if cert:
                cert = cert.group() + b"\n"
                public = run("openssl", "x509", "-pubkey", "-noout", data=cert)
                public = run("openssl", "pkey", "-pubin", "-outform", "DER", data=public)
                pin = "sha256//" + base64.b64encode(hashlib.sha256(public).digest()).decode()
                gwt = run("curl", "--silent", "--show-error", "--insecure", "--pinnedpubkey", pin,
                          "--max-time", "5", "-o", "/dev/null", "-w", "%{http_code}", "https://127.0.0.1/")
                if gwt in {b"200", b"302"}:
                    return main, cert, pin
        except (AssertionError, OSError, subprocess.SubprocessError):
            pass
        time.sleep(1)
    raise RuntimeError("Main, write lease and GWT HTTPS failed readiness")

main, leaf, pin = readiness()
leaf_sha = hashlib.sha256(run("openssl", "x509", "-outform", "DER", data=leaf)).hexdigest()
calls = []
token = None
cookie = home / f"{phase}.cookie"
header = home / f"{phase}.xsrf"
session = "/services/session/v1"
config = "/services/configuration/v2/configurableComponents/configurations"
pid = "org.eclipse.kura.broker.artemis.xml.BrokerInstance"

def api(path, method="GET", payload=None, expected=(200,)):
    args = ["curl", "--silent", "--show-error", "--insecure", "--pinnedpubkey", pin,
            "--max-time", "20", "-b", str(cookie), "-c", str(cookie), "-w", "\n%{http_code}", "-X", method]
    if token:
        header.write_text(f"X-XSRF-Token: {token}\n")
        args.extend(("-H", "@" + str(header)))
    if payload is not None:
        args.extend(("-H", "Content-Type: application/json", "--data-binary", "@-"))
    args.append("https://127.0.0.1" + path)
    reply = subprocess.run(args, input=json.dumps(payload).encode() if payload is not None else None,
                           capture_output=True, check=False, timeout=22)
    raw, code = reply.stdout.rsplit(b"\n", 1)
    evidence = {"method": method, "path": path, "http": int(code), "exit": reply.returncode}
    calls.append(evidence)
    with (home / f"{phase}.http.jsonl").open("a") as out:
        out.write(json.dumps(evidence) + "\n")
    if reply.returncode != 0 or int(code) not in expected:
        (home / f"{phase}.last-error.json").write_bytes(raw)
        raise RuntimeError(f"HTTPS request did not succeed: {evidence}")
    return json.loads(raw) if raw else None

def login():
    global token
    password_file = home / "admin.password"
    login_secret = password_file.read_text() if password_file.exists() else "admin"
    status = api(session + "/login/password", "POST", {"username": "admin", "password": login_secret})
    token = api(session + "/xsrfToken")["xsrfToken"]
    if status["passwordChangeNeeded"]:
        assert phase == "seed" and not password_file.exists()
        new = "R296Fixture!" + secrets.token_urlsafe(24)
        api(session + "/changePassword", "POST", {"currentPassword": "admin", "newPassword": new},
            expected=(200, 204))
        with password_file.open("x") as out:
            out.write(new)
        token = api(session + "/xsrfToken")["xsrfToken"]

def lookup():
    reply = api(config + "/byPid", "POST", {"pids": [pid]})
    rows = [p for p in reply["configs"] if p["pid"] == pid]
    if not rows:
        return {}
    cfg, = rows
    return cfg["properties"]

def digest(value):
    return hashlib.sha256(value).hexdigest()

def active_snapshot():
    path = max(Path("/opt/eclipse/kura/user/snapshots").glob("snapshot_*.xml"),
               key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    return {"name": path.name, "sha256": digest(path.read_bytes())}

def fixture_configuration():
    private = home / "tls-private"
    store = (private / "stores.pass").read_text().strip()
    mqtt = (private / "mqtt.pass").read_text().strip()
    data = "/opt/eclipse/kura/user/r296-artemis"
    keys = "/etc/kura/r296-artemis" if phase == "seed" else "/usr/local/share/yofc-r296-artemis"
    acceptor = ("tcp://127.0.0.1:28983?protocols=MQTT;sslEnabled=true;needClientAuth=true;"
                f"keyStorePath={keys}/broker-key.p12;keyStoreType=PKCS12;keyStorePassword={store};"
                f"trustStorePath={keys}/broker-trust.p12;trustStoreType=PKCS12;trustStorePassword={store};"
                "enabledProtocols=TLSv1.2")
    permissions = ("createNonDurableQueue", "deleteNonDurableQueue", "createDurableQueue",
                   "deleteDurableQueue", "createAddress", "deleteAddress", "consume", "browse", "send")
    grants = "\n".join(f'<permission type="{p}" roles="r296-mqtt"/>' for p in permissions)
    xml = f'''<configuration xmlns="urn:activemq">
  <core xmlns="urn:activemq:core">
    <name>yofc-artemis-r296</name>
    <persistence-enabled>true</persistence-enabled>
    <journal-type>NIO</journal-type>
    <bindings-directory>{data}/bindings</bindings-directory>
    <journal-directory>{data}/journal</journal-directory>
    <paging-directory>{data}/paging</paging-directory>
    <large-messages-directory>{data}/large-messages</large-messages-directory>
    <security-enabled>true</security-enabled>
    <acceptors><acceptor name="r296-mqtt-tls">{acceptor}</acceptor></acceptors>
    <security-settings><security-setting match="#">{grants}</security-setting></security-settings>
    <address-settings><address-setting match="#">
      <auto-create-addresses>true</auto-create-addresses>
      <auto-create-queues>true</auto-create-queues>
    </address-setting></address-settings>
  </core>
</configuration>'''
    return {
        "enabled": {"type": "BOOLEAN", "value": True},
        "brokerXml": {"type": "STRING", "value": xml},
        "requiredProtocols": {"type": "STRING", "value": ["MQTT"]},
        "users": {"type": "STRING", "value": f"r296-client={mqtt}|r296-mqtt"},
    }

login()
wanted = fixture_configuration()
fixture_sha = digest(json.dumps(wanted,sort_keys=True).encode())
if phase == "seed":
    before = lookup()
    assert before and before["enabled"]["value"] is False
    with (home / "broker-update.intent").open("x") as out:
        out.write(f"{pid}\t{fixture_sha}\n")
        out.flush()
        os.fsync(out.fileno())
    api(config + "/_update", "PUT", {"configs": [{"pid": pid, "properties": wanted}], "takeSnapshot": True},
        expected=(200, 204))
elif phase == "repair-path":
    failed = json.loads((home / "seed.facts.json").read_text())
    assert failed["main"] == main and failed["configMatches"]
    assert not (home / "seed.publish-dispatch").exists()
    before = lookup()
    assert before["brokerXml"]["value"] == wanted["brokerXml"]["value"].replace(
        "/usr/local/share/yofc-r296-artemis", "/etc/kura/r296-artemis")
    for name in ("enabled","requiredProtocols","users"):
        assert before[name]["value"]==wanted[name]["value"], name
    with (home / "broker-path-repair.intent").open("x") as out:
        out.write(f"{pid}\t{fixture_sha}\n")
        out.flush()
        os.fsync(out.fileno())
    api(config + "/_update", "PUT", {"configs": [{"pid": pid, "properties": wanted}], "takeSnapshot": True},
        expected=(200, 204))
elif phase == "restored":
    assert (home / "broker-path-repair.intent").read_text().split() == [pid, fixture_sha]

found = lookup()
expected_config = False
if found:
    expected_config = all(found.get(k,{}).get("value") == v["value"] for k,v in wanted.items())
if phase != "missing":
    assert expected_config, {k: found.get(k,{}).get("value") == v["value"] for k,v in wanted.items()}
if phase in {"restored", "missing"}:
    original = json.loads((home / "stable-baseline.facts.json").read_text())
    assert original["gwtLeafSha256"] == leaf_sha
    original_snapshot = Path("/opt/eclipse/kura/user/snapshots") / original["snapshot"]["name"]
    assert digest(original_snapshot.read_bytes()) == original["snapshot"]["sha256"]
assert main == main_identity()
facts = {"phase": phase, "root": identity[0], "boot": boot, "main": main, "gwtLeafSha256": leaf_sha,
         "brokerPid": pid, "configSha256": fixture_sha, "configMatches": expected_config,
         "configurationReportedByRest": bool(found), "snapshot": active_snapshot(), "http": calls}
with (home / f"{phase}.facts.json").open("x") as out:
    json.dump(facts, out, indent=2, sort_keys=True)
print(json.dumps(facts, indent=2, sort_keys=True))
