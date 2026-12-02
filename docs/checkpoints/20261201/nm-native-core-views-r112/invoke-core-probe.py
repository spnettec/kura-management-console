import json
import re
import selectors
import subprocess
import sys
from pathlib import Path
from time import monotonic

assert sys.argv[1] in ("before", "after")
stage = sys.argv[1]
directory = Path("/opt/eclipse/kura/log/r112")
previous = set(directory.glob("view-*.json"))
bundle = "yofc.acceptance.native.core.views.r112"
jar = "file:/opt/eclipse/kura/data/r112-bundle/native-core-views.jar"
with subprocess.Popen(["/usr/bin/telnet", "127.0.0.1", "5002"], stdin=subprocess.PIPE,
                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
    with selectors.DefaultSelector() as poll:
        poll.register(proc.stdout, selectors.EVENT_READ)

        def receive():
            buffer = bytearray()
            deadline = monotonic() + 65
            while monotonic() < deadline:
                if not poll.select(max(0, deadline - monotonic())):
                    break
                packet = proc.stdout.read1(32768)
                if not packet:
                    break
                buffer.extend(packet)
                if buffer.endswith(b"g! "):
                    return bytes(buffer).decode("utf-8", errors="replace")
            raise RuntimeError("local Gogo reply did not finish: " + bytes(buffer[-400:]).decode(errors="replace"))

        def gogo(command):
            proc.stdin.write((command + "\n").encode())
            proc.stdin.flush()
            return receive()

        receive()
        original = gogo("ss " + bundle)
        if len(sys.argv) == 3:
            assert stage == "before" and sys.argv[2].isdigit()
            ident = sys.argv[2]
            assert re.search(r"(?m)^" + ident + r"\s+INSTALLED\s+" + re.escape(bundle), original), original
            recorded = gogo("bundle " + ident)
            assert jar in recorded and bundle in recorded, recorded
        else:
            assert not re.search(r"(?m)^\d+\s+\w+\s+" + re.escape(bundle), original), original
            installed = gogo("install " + jar)
            match = re.search(r"Bundle (?:ID:|id is)\s+(\d+)", installed)
            assert match, installed
            ident = match[1]
        try:
            started = gogo("start " + ident)
            now = set(directory.glob("view-*.json")) - previous
            assert len(now) == 1, started
            value = json.loads(next(iter(now)).read_text())
            print(json.dumps(value, sort_keys=True), flush=True)
            Path(f"core-views-{stage}.json").write_text(json.dumps(value, sort_keys=True) + "\n")
            main = int(subprocess.check_output(["systemctl", "show", "-P", "MainPID", "kura.service"]))
            assert value["mainPid"] == main
            expected = "UNINITIALIZED_REFUSED" if stage == "before" else "CONFIRMED_VIEWS_READ"
            assert value["state"] == expected, value
        finally:
            stopped = gogo("stop " + ident)
            removed = gogo("uninstall " + ident)
            # Gogo reports exceptions in output. Also read the bundle list again.
            assert not re.search(r"Exception|Error", stopped + removed), stopped + removed
            assert not re.search(r"(?m)^\d+\s+\w+\s+" + re.escape(bundle), gogo("ss " + bundle))
            print("Probe bundle uninstalled from Kura Main", flush=True)
        proc.terminate()
