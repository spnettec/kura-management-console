import os, socket, sys, threading
port=int(sys.argv[1])
assert port in (443, 9443)
with socket.create_connection(('127.0.0.1',port),timeout=5) as sock:
    sock.settimeout(None)
    def feed():
        try:
            while data:=os.read(0,65536):
                sock.sendall(data)
            sock.shutdown(socket.SHUT_WR)
        except OSError:
            pass
    threading.Thread(target=feed,daemon=True).start()
    while data:=sock.recv(65536):
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
