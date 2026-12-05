import ipaddress
import secrets
import socket
import struct
import sys

server, label, target, transport = sys.argv[1:]
target_ip = ipaddress.ip_address(target)
family = socket.AF_INET6 if ":" in server else socket.AF_INET
qtype = 1 if target_ip.version == 4 else 28
request_id = secrets.randbelow(65536)
name = b"".join(bytes([len(segment)]) + segment.encode("ascii") for segment in label.split(".")) + b"\0"
question = name + struct.pack("!HH", qtype, 1)
query = struct.pack("!6H", request_id, 0x0100, 1, 0, 0, 0) + question

def read_bytes(conn, size):
    result = b""
    while len(result) < size:
        piece = conn.recv(size - len(result))
        if not piece:
            raise EOFError("DNS reply closed")
        result += piece
    return result

if transport == "tcp":
    with socket.socket(family, socket.SOCK_STREAM) as dns:
        dns.settimeout(3)
        dns.connect((server, 53))
        dns.sendall(struct.pack("!H", len(query)) + query)
        length, = struct.unpack("!H", read_bytes(dns, 2))
        reply = read_bytes(dns, length)
elif transport == "udp":
    with socket.socket(family, socket.SOCK_DGRAM) as dns:
        dns.settimeout(3)
        dns.connect((server, 53))
        dns.send(query)
        reply = dns.recv(4096)
else:
    raise ValueError(transport)

def skip_name(packet, offset):
    while packet[offset]:
        count = packet[offset]
        if count & 0xc0 == 0xc0:
            return offset + 2
        assert count < 64
        offset += 1 + count
    return offset + 1

response_id, flags, questions, answers, _, _ = struct.unpack_from("!6H", reply)
assert response_id == request_id and flags & 0x8000 and flags & 0x0080
assert (flags & 0x000f) == 0 and questions == 1, (hex(flags), questions, answers)
offset = skip_name(reply, 12) + 4
values = []
for _ in range(answers):
    start = skip_name(reply, offset)
    kind, dns_class, _, length = struct.unpack_from("!HHIH", reply, start)
    offset = start + 10 + length
    if kind == qtype and dns_class == 1:
        values.append(ipaddress.ip_address(reply[start + 10:offset]))
assert values == [target_ip], (values, target)
print(f"DNS {transport.upper()} server={server} label={label} family=IPv{target_ip.version} value={target}")
