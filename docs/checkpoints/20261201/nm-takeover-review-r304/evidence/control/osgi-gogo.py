"""Minimal telnet client for the Equinox Gogo console (IAC negotiation + line commands)."""
import socket, sys, time
IAC, SB, SE, WILL, WONT, DO, DONT = 255, 250, 240, 251, 252, 253, 254
def negotiate(data, s):
    out = bytearray(); i = 0
    while i < len(data):
        b = data[i]
        if b != IAC: out.append(b); i += 1; continue
        cmd = data[i + 1]
        if cmd == IAC: out.append(IAC); i += 2; continue
        if cmd == SB:
            j = data.index(bytes([IAC, SE]), i); i = j + 2; continue
        opt = data[i + 2]; i += 3
        if cmd == DO and opt in (24, 31):   # TTYPE, NAWS
            s.sendall(bytes([IAC, WILL, opt]))
            if opt == 24: s.sendall(bytes([IAC, SB, 24, 0]) + b"xterm" + bytes([IAC, SE]))
            else: s.sendall(bytes([IAC, SB, 31, 0, 120, 0, 40, IAC, SE]))
        elif cmd == DO: s.sendall(bytes([IAC, WONT, opt]))
        elif cmd == WILL: s.sendall(bytes([IAC, DO, opt]) if opt in (1, 3) else bytes([IAC, DONT, opt]))
    return bytes(out)
def run(cmds, wait=3.0):
    s = socket.create_connection(("127.0.0.1", 5002), timeout=10); s.settimeout(1.0); out = b""
    def drain():
        nonlocal out
        try:
            while True:
                chunk = s.recv(65536)
                if not chunk: break
                out += negotiate(chunk, s)
        except socket.timeout: pass
    drain(); time.sleep(0.5); drain()
    for c in cmds:
        s.sendall(c.encode() + b"\r\n"); time.sleep(1.5); drain()
    s.close(); return out.decode(errors="replace")
text = run(sys.argv[1:])
print("\n".join(l for l in text.splitlines() if l.strip()))
