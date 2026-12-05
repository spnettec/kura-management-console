import socket, struct, sys, time
frames=[]
with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as r:
    r.bind((sys.argv[1], 3)); r.settimeout(0.5); until=time.monotonic()+5
    while time.monotonic()<until:
        try: f=r.recv(4096)
        except TimeoutError: continue
        if len(f)<62 or f[12:14]!=b"\x86\xdd": continue
        frames.append(f)
print("ipv6 frames", len(frames))
for f in frames:
    ip6=f[14:]; plen=int.from_bytes(ip6[4:6],"big"); nh=ip6[6]
    line=f"frame={len(f)} payload_len={plen} nh={nh}"
    if nh==44:
        of=int.from_bytes(ip6[40:42],"big"); ident=int.from_bytes(ip6[44:48],"big")
        line+=f" frag offset_units={of>>3} more={of&1} id={ident} bytes_after={len(ip6)-48}"
    print(line)
