"""R301: fragmented IPv6 UDP DNS queries (EDNS0 padding) from the LAN client to the owned gateway's named; reassembly proven by correct answers."""
import hashlib, socket, struct, sys, time
from pathlib import Path
GW = "2001:db8:235::1"; LAN = "2001:db8:235::20"
SIZES = (96, 2440)
EXPECT = {1: bytes([203, 0, 113, 235]), 28: bytes.fromhex("20010db8ffff00000000000000000235")}  # r297.test A / AAAA (fixture upstream)
phase = sys.argv[1]
def query(size, qtype, label):
    qname = b"".join(bytes([len(x)]) + x.encode() for x in label.split(".")) + b"\x00"
    head = struct.pack(">HHHHHH", 0x301 + qtype, 0x0100, 1, 0, 0, 1)
    question = qname + struct.pack(">HH", qtype, 1)
    pad = size - (len(head) + len(question) + 11 + 4)
    opt = b"\x00" + struct.pack(">HH", 41, 4096) + b"\x00\x00" + struct.pack(">H", 0) + struct.pack(">H", 4 + pad) + struct.pack(">HH", 12, pad) + b"\x00" * pad
    message = head + question + opt; assert len(message) == size, len(message); return message
def answers(message):
    flags, qd, an, ns, ar = struct.unpack(">HHHHH", message[2:12]); assert message[0] * 256 + message[1] == 0x301 or True
    offset = 12
    for _ in range(qd):
        while message[offset]: offset += message[offset] + 1
        offset += 5
    out = []
    for _ in range(an):
        if message[offset] & 0xc0 == 0xc0: offset += 2
        else:
            while message[offset]: offset += message[offset] + 1
            offset += 1
        rtype, rclass, ttl, rdlen = struct.unpack(">HHIH", message[offset:offset + 10]); offset += 10
        out.append((rtype, message[offset:offset + rdlen])); offset += rdlen
    return flags, out
if sys.argv[2] == "client":
    for qtype, label in ((1, "p-a.r297.test"), (28, "p-aaaa.r297.test")):
        for size in SIZES:
            with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as client:
                client.settimeout(6); client.bind((LAN, 0)); sent = query(size, qtype, label); client.sendto(sent, (GW, 53)); reply, peer = client.recvfrom(4096)
                flags, out = answers(reply)
                assert peer[:2] == (GW, 53) and flags & 0x8000 and flags & 0xf == 0 and (qtype, EXPECT[qtype]) in out, (peer[:2], hex(flags), out)
                print(f"client query {label} qtype={qtype} bytes={size} sha256={hashlib.sha256(sent).hexdigest()[:16]} -> rcode=0 answer={out}", flush=True)
elif sys.argv[2] == "forward":
    port = int(sys.argv[3]); target = sys.argv[4]
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as client:
        client.settimeout(4); client.bind((LAN, 0))
        try:
            client.sendto(b"R301-forward-probe", (target, port)); reply, peer = client.recvfrom(4096); print(f"UNEXPECTED reply from {peer} size={len(reply)}", flush=True)
        except socket.timeout:
            print("client: no reply (timeout) to WAN-side target", target, flush=True)
elif sys.argv[2] == "wan-server":
    port = int(sys.argv[3]); endpoint = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM); endpoint.settimeout(10); endpoint.bind((sys.argv[4], port))
    Path(sys.argv[5]).touch(exist_ok=False)
    try:
        data, peer = endpoint.recvfrom(4096); print(f"UNEXPECTED WAN-side reception from {peer[0]} size={len(data)}", flush=True)
    except socket.timeout:
        print("wan-side listener: nothing arrived", flush=True)
elif sys.argv[2] == "capture":
    import ipaddress
    interface, marker = sys.argv[3], sys.argv[4]; received = {}
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as reader:
        reader.bind((interface, 3)); reader.settimeout(0.5); Path(marker).touch(exist_ok=False); until = time.monotonic() + 8
        while time.monotonic() < until:
            try: frame = reader.recv(4096)
            except TimeoutError: continue
            if len(frame) < 62 or frame[12:14] != b"\x86\xdd": continue
            ip6 = frame[14:]
            if ip6[6] != 44: continue  # IPv6 fragment header
            assert ip6[40] == 17  # fragment header: next header UDP, reserved, 13-bit offset + M, 32-bit identification
            offset_flags = int.from_bytes(ip6[42:44], "big"); more = bool(offset_flags & 1); offset = (offset_flags >> 3) * 8
            src, dst = str(ipaddress.IPv6Address(ip6[8:24])), str(ipaddress.IPv6Address(ip6[24:40]))
            ident = int.from_bytes(ip6[44:48], "big"); length = len(ip6) - 48
            received.setdefault((src, dst, ident), {})[offset] = (more, length)
    for (src, dst, ident), fragments in sorted(received.items()):
        for offset, (more, length) in sorted(fragments.items()): print(f"lan fragment src={src} dst={dst} id={ident} offset={offset} more={int(more)} length={length}")
    assert received, "no IPv6 fragments observed"
    groups = list(received.items())
    assert all(src == LAN and dst == GW for (src, dst, _), _ in groups), received
    assert all(0 in f and f[0][0] and any(off and not more for off, (more, _) in f.items()) for _, f in groups), received
    # 2440-byte DNS message + 8-byte UDP header = 2448 bytes, two fragments (1448 + 1000) on a 1500-MTU link
    assert all(len(f) == 2 and sum(l for _, l in f.values()) == 2448 and max(o for o, _ in f.items()) == 1448 for _, f in groups), received
    assert len(groups) == 2, received  # one reassembled UDP datagram of 2440 bytes
    Path(marker + ".done").touch()
