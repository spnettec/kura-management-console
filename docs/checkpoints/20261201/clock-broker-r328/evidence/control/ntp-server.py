"""Static NTP server for the clock-broker check: answers with the system time plus a fixed offset (seconds)."""
import socket, struct, sys, time
address, offset = sys.argv[1], float(sys.argv[2])
NTP = 2208988800
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.bind((address, 123)); print('serving', address, 'offset', offset, flush=True)
    while True:
        packet, peer = s.recvfrom(1024)
        if len(packet) < 48: continue
        now = time.time() + offset + NTP
        whole, frac = int(now), int((now - int(now)) * (1 << 32))
        reply = struct.pack('!BBBbIII', 0x1c, 2, 6, -6, 0, 0, 0) + struct.pack('!II', whole, frac) \
            + packet[40:48] + struct.pack('!II', whole, frac) + struct.pack('!II', whole, frac)
        s.sendto(reply, peer)
