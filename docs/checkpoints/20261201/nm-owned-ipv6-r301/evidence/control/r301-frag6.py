"""R301: fragmented dual-size UDP over IPv6 between the LAN client and the owned gateway itself (INPUT path, reassembly + reply)."""
import hashlib, ipaddress, socket, sys, time
from pathlib import Path
GW, LAN = "2001:db8:235::1", "2001:db8:235::20"
SIZES = (96, 2440)
phase = sys.argv[1]
def payload(size): return hashlib.shake_256(f"R301-{phase}-{size}".encode()).digest(size)
if sys.argv[2] == "server":
    port = int(sys.argv[3]); endpoint = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM); endpoint.settimeout(12)
    endpoint.bind((GW, port)); Path(sys.argv[4]).touch(exist_ok=False); pending = set(SIZES)
    while pending:
        data, peer = endpoint.recvfrom(4096); assert peer[0] == LAN and len(data) in pending, (peer, len(data))
        endpoint.sendto(data, peer); pending.remove(len(data)); print(f"gateway received size={len(data)} from {peer[0]} sha256={hashlib.sha256(data).hexdigest()}", flush=True)
elif sys.argv[2] == "client":
    port = int(sys.argv[3])
    for size in SIZES:
        with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as client:
            client.settimeout(6); client.bind((LAN, 0)); sent = payload(size); client.sendto(sent, (GW, port)); reply, peer = client.recvfrom(4096)
            assert peer == (GW, port) and reply == sent, (peer, len(reply)); print(f"client return size={size} sha256={hashlib.sha256(reply).hexdigest()}", flush=True)
elif sys.argv[2] == "forward":
    # LAN client -> WAN-side address: expected to be dropped by the frozen owned policy (no IPv6 forward accept) even with system forwarding on.
    port = int(sys.argv[3]); target = sys.argv[4]
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as client:
        client.settimeout(4); client.bind((LAN, 0)); sent = payload(96)
        try:
            client.sendto(sent, (target, port)); reply, peer = client.recvfrom(4096); print(f"UNEXPECTED reply from {peer} size={len(reply)}", flush=True)
        except socket.timeout:
            print("client: no reply (timeout) to WAN-side target", target, flush=True)
elif sys.argv[2] == "wan-server":
    port = int(sys.argv[3]); endpoint = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM); endpoint.settimeout(9); endpoint.bind((sys.argv[4], port))
    Path(sys.argv[5]).touch(exist_ok=False)
    try:
        data, peer = endpoint.recvfrom(4096); print(f"UNEXPECTED WAN-side reception from {peer[0]} size={len(data)}", flush=True)
    except socket.timeout:
        print("wan-side listener: nothing arrived", flush=True)
elif sys.argv[2] == "capture":
    interface, marker = sys.argv[3], sys.argv[4]; received = {}
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as reader:
        reader.bind((interface, 3)); reader.settimeout(0.5); Path(marker).touch(exist_ok=False); until = time.monotonic() + 9
        while time.monotonic() < until:
            try: frame = reader.recv(4096)
            except TimeoutError: continue
            if len(frame) < 62 or frame[12:14] != b"\x86\xdd": continue
            ip6 = frame[14:]
            if ip6[6] != 44: continue  # next header: fragment
            offset_flags = int.from_bytes(ip6[40:42], "big"); more = bool(offset_flags & 1); offset = (offset_flags >> 3) * 8
            src, dst = str(ipaddress.IPv6Address(ip6[8:24])), str(ipaddress.IPv6Address(ip6[24:40]))
            ident = int.from_bytes(ip6[44:48], "big"); length = len(ip6) - 48
            received.setdefault((src, dst, ident), {})[offset] = (more, length)
    for (src, dst, ident), fragments in sorted(received.items()):
        for offset, (more, length) in sorted(fragments.items()): print(f"lan fragment src={src} dst={dst} id={ident} offset={offset} more={int(more)} length={length}")
    assert received, "no IPv6 fragments observed"
    for (src, dst, ident), fragments in received.items():
        assert 0 in fragments and fragments[0][0] is True and any(off and not more for off, (more, _) in fragments.items()), (src, dst, fragments)
        assert src in (LAN, GW) and dst in (LAN, GW)
    Path(marker + ".done").touch()
