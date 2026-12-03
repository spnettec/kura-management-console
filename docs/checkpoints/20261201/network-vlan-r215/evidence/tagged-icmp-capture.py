import ipaddress
from pathlib import Path
import socket
import struct
import sys
import time

tagged = 0x8100
ancillary_level = 263
auxdata = 8
vlan_valid = 1 << 4
socket_timeout = 14
host = sys.argv[1]
expected = {
    (4, f"192.0.2.{host}", "192.0.2.20", 8),
    (4, "192.0.2.20", f"192.0.2.{host}", 0),
    (6, f"2001:db8:215::{host}", "2001:db8:215::20", 128),
    (6, "2001:db8:215::20", f"2001:db8:215::{host}", 129),
}
found = set()
deadline = time.monotonic() + socket_timeout
with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as capture:
    capture.setsockopt(ancillary_level, auxdata, 1)
    capture.bind(("y215wire", 3))
    capture.settimeout(1)
    Path(sys.argv[2]).touch(exist_ok=False)
    while time.monotonic() < deadline and found != expected:
        try:
            frame, control, _, _ = capture.recvmsg(2048, 256)
        except TimeoutError:
            continue
        ether = int.from_bytes(frame[12:14], "big")
        offset = 14
        vlan = None
        if ether == tagged:
            vlan = int.from_bytes(frame[14:16], "big") & 0xfff
            ether = int.from_bytes(frame[16:18], "big")
            offset = 18
        for level, kind, data in control:
            if level == ancillary_level and kind == auxdata and len(data) >= 20:
                flags, _, _, _, _, tci, _ = struct.unpack_from("=IIIHHHH", data)
                if flags & vlan_valid:
                    vlan = tci & 0xfff
        if vlan != 215:
            continue
        ip = frame[offset:]
        if ether == 0x0800 and len(ip) >= 21 and ip[9] == 1:
            row = (4, str(ipaddress.ip_address(ip[12:16])), str(ipaddress.ip_address(ip[16:20])),
                   ip[(ip[0] & 0xf) * 4])
        elif ether == 0x86dd and len(ip) >= 41 and ip[6] == 58:
            row = (6, str(ipaddress.ip_address(ip[8:24])), str(ipaddress.ip_address(ip[24:40])), ip[40])
        else:
            continue
        if row in expected and row not in found:
            found.add(row)
            print(f"802.1Q vid={vlan} IPv{row[0]} src={row[1]} dst={row[2]} icmp={row[3]}", flush=True)
if found != expected:
    raise SystemExit(f"Missing tagged rows: {sorted(expected - found)}")
