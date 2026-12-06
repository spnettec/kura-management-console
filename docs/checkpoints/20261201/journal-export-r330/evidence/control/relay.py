#!/usr/bin/env python3
"""Relay host 127.0.0.1:<port> to a guest TCP port through `orbctl run` stdin/stdout (the guest has no host-reachable IP)."""
import socket, subprocess, sys, threading
machine, port, target = sys.argv[1], int(sys.argv[2]), sys.argv[3]
GUEST = r'''
import socket, sys, threading
s = socket.create_connection(("127.0.0.1", int(sys.argv[1])))
def up():
    while True:
        b = sys.stdin.buffer.read1(65536)
        if not b: break
        s.sendall(b)
    try: s.shutdown(socket.SHUT_WR)
    except OSError: pass
t = threading.Thread(target=up, daemon=True); t.start()
while True:
    b = s.recv(65536)
    if not b: break
    sys.stdout.buffer.write(b); sys.stdout.buffer.flush()
'''
def pump(src_get, dst_write):
    try:
        while True:
            b = src_get(65536)
            if not b: break
            dst_write(b)
    except OSError: pass
def handle(conn):
    p = subprocess.Popen(['orbctl', 'run', '-m', machine, '-u', 'root', 'python3', '-c', GUEST, str(target)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    threading.Thread(target=pump, args=(conn.recv, lambda b: (p.stdin.write(b), p.stdin.flush())), daemon=True).start()
    pump(p.stdout.read1, conn.sendall)
    try: conn.shutdown(socket.SHUT_WR)
    except OSError: pass
    try: p.stdin.close()
    except OSError: pass
server = socket.socket(); server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(('127.0.0.1', port)); server.listen(16)
print(f'relay 127.0.0.1:{port} -> {machine}:{target}', flush=True)
while True:
    conn, _ = server.accept()
    threading.Thread(target=handle, args=(conn,), daemon=True).start()
