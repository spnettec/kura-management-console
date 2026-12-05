import socket, sys, time
n=0
with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as r:
    r.bind((sys.argv[1], 3)); r.settimeout(0.5); until=time.monotonic()+4
    while time.monotonic()<until and n<3:
        try: f=r.recv(4096)
        except TimeoutError: continue
        if len(f)<62 or f[12:14]!=b"\x86\xdd": continue
        n+=1; print(len(f), f[:80].hex(), "addr=", r.recvmsg.__name__ and socket.AddressFamily.AF_PACKET.name)
