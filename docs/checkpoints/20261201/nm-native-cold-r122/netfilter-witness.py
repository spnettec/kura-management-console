"""Read-only comparison of installed R122 firewall evidence for one physical boot."""
import hashlib
import json
import re
import socket
import struct
import subprocess
import sys
from pathlib import Path


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def generation():
    sequence = 0x594F4630
    header = struct.Struct("=IHHII")
    request = header.pack(20, (10 << 8) + 16, 1, sequence, 0) + bytes(4)
    with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 12) as netlink:
        netlink.bind((0, 0))
        netlink.settimeout(4)
        netlink.sendto(request, (0, 0))
        reply, peer = netlink.recvfrom(4096)
    length, kind, _, returned, _ = header.unpack_from(reply)
    assert peer == (0, 0) and length == len(reply) and kind == (10 << 8) + 15 and returned == sequence
    pos = 20
    found = []
    while pos < length:
        size, tag = struct.unpack_from("=HH", reply, pos)
        assert 4 <= size <= length - pos
        if tag & 0x3fff == 1:
            assert size == 8
            found.append(struct.unpack_from(">I", reply, pos + 4)[0])
        pos += (size + 3) & ~3
    assert pos == length and len(found) == 1 and found[0] > 0
    return found[0]


def normalized(value):
    if isinstance(value, list):
        return [normalized(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for name, content in value.items():
        if name == "counter" and isinstance(content, dict):
            result[name] = {key: 0 if key in ("packets", "bytes") else normalized(item)
                            for key, item in content.items()}
        else:
            result[name] = normalized(content)
    return result


def sample():
    previous = generation()
    raw = subprocess.check_output(["nft", "-j", "-a", "-p", "list", "ruleset"])
    rows = [row for row in json.loads(raw)["nftables"] if "metainfo" not in row]
    assert all(len(row) == 1 for row in rows)
    assert {row["table"]["family"] for row in rows if "table" in row} == {"ip", "ip6"}
    families = {}
    for family in ("ipv4", "ipv6"):
        result = subprocess.check_output(["/usr/libexec/kura-firewall-publish/worker", "--read-family", family],
                                         text=True, timeout=12).strip()
        assert re.fullmatch(r"[0-9a-f]{64}", result)
        families[family] = result
    current = generation()
    assert previous == current
    canonical = json.dumps(normalized(rows), sort_keys=True, separators=(",", ":")).encode()
    return dict(generation=current, rawSha256=sha(raw), normalizedJsonSha256=sha(canonical),
                nativeFamilySha256=families,
                rows={key: sum(key in row for row in rows) for key in ("table", "chain", "rule")})


if __name__ == "__main__":
    assert len(sys.argv) == 1
    print(json.dumps(sample(), sort_keys=True))
