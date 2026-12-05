"""R298: fragmented dual-size UDP through the owned gateway's NAT (IPv4), adapted from R219's proofs to the R297 scene."""
import hashlib, ipaddress, json, os, selectors, socket, subprocess, sys, time
from pathlib import Path
LAN, WAN, TRANSLATED = "192.0.2.10", "198.51.100.20", "198.51.100.1"
SIZES = (96, 2440)
phase = sys.argv[1]
def payload(size): return hashlib.shake_256(f"R298-{phase}-{size}".encode()).digest(size)
def ns(name, *args): return subprocess.run(["ip", "netns", "exec", name, *args], check=True, capture_output=True, text=True)
def counters(name):
    out = ns(name, "cat", "/proc/net/snmp").stdout
    rows = out.splitlines(); result = {}
    for i in range(0, len(rows) - 1, 2):
        keys, values = rows[i].split(), rows[i + 1].split()
        for k, v in zip(keys[1:], values[1:]): result[f"{keys[0].rstrip(':')}.{k}"] = int(v)
    return result
if sys.argv[2] == "server":
    port = int(sys.argv[3]); expected = sys.argv[4]
    endpoint = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); endpoint.settimeout(8); endpoint.bind((WAN, port))
    Path(sys.argv[5]).touch(exist_ok=False); pending = set(SIZES)
    while pending:
        data, peer = endpoint.recvfrom(4096); assert peer[0] == expected and len(data) in pending, (peer, len(data))
        endpoint.sendto(data, peer); pending.remove(len(data)); print(f"server received size={len(data)} from {peer[0]} sha256={hashlib.sha256(data).hexdigest()}", flush=True)
elif sys.argv[2] == "client":
    port = int(sys.argv[3])
    for size in SIZES:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
            client.settimeout(6); client.setsockopt(socket.IPPROTO_IP, 10, 0)  # IP_MTU_DISCOVER = PMTUDISC_DONT
            client.bind((LAN, 0)); sent = payload(size); client.sendto(sent, (WAN, port)); reply, peer = client.recvfrom(4096)
            assert peer == (WAN, port) and reply == sent, (peer, len(reply)); print(f"client return size={size} sha256={hashlib.sha256(reply).hexdigest()}", flush=True)
elif sys.argv[2] == "capture":
    interface, marker = sys.argv[3], sys.argv[4]; received = {}
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as reader:
        reader.bind((interface, 3)); reader.settimeout(0.5); Path(marker).touch(exist_ok=False); until = time.monotonic() + 7
        while time.monotonic() < until and not any(offset and not more for group, fragments in received.items() for offset, (more, length) in fragments.items()):
            try: frame = reader.recv(4096)
            except TimeoutError: continue
            if len(frame) < 34 or frame[12:14] != b"\x08\x00" or frame[23] != 17: continue
            layer = frame[14:]; field = int.from_bytes(layer[6:8], "big")
            if field & 0x1fff == 0 and not field & 0x2000: continue  # unfragmented datagram
            src, dst = str(ipaddress.ip_address(layer[12:16])), str(ipaddress.ip_address(layer[16:20]))
            received.setdefault((src, dst, int.from_bytes(layer[4:6], "big")), {})[(field & 0x1fff) * 8] = (bool(field & 0x2000), int.from_bytes(layer[2:4], "big"))
    for (src, dst, identity), fragments in sorted(received.items()):
        for offset, (more, length) in sorted(fragments.items()): print(f"wan fragment src={src} dst={dst} id={identity} offset={offset} more={int(more)} length={length}")
    assert received and all(src == TRANSLATED and dst == WAN for (src, dst, _), fragments in received.items()), received
    assert any(offset and not more for fragments in received.values() for offset, (more, length) in fragments.items()), received
    assert all(length <= 1500 for fragments in received.values() for offset, (more, length) in fragments.items())
    Path(marker + ".done").touch()
