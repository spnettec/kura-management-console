"""R319: fragmented IPv6 UDP (2440 B) from the LAN v6 client through the owned gateway's IPv6 NAT to the WAN side; capture on the WAN peer."""
import hashlib, ipaddress, socket, sys, time
from pathlib import Path
LAN, GW_LAN, WAN_SERVER, WAN_GW, TRANSLATED = '2001:db8:235::20', '2001:db8:235::1', '2001:db8:235:237::77', '2001:db8:235:237::1', '2001:db8:235:237::1'
SIZES = (96, 2440)
def payload(size, phase): return hashlib.shake_256(f'R319-{phase}-{size}'.encode()).digest(size)
mode, phase = sys.argv[1], sys.argv[2]
if mode == 'server':
    port = int(sys.argv[3]); s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM); s.settimeout(12); s.bind((WAN_SERVER, port)); Path(sys.argv[4]).touch(exist_ok=False)
    pending = set(SIZES)
    while pending:
        data, peer = s.recvfrom(4096); assert peer[0] == TRANSLATED and len(data) in pending, (peer, len(data))
        s.sendto(data, peer); pending.remove(len(data)); print(f'server received size={len(data)} from {peer[0]} sha256={hashlib.sha256(data).hexdigest()[:16]}', flush=True)
elif mode == 'client':
    port = int(sys.argv[3])
    for size in SIZES:
        with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as c:
            c.settimeout(8); c.bind((LAN, 0)); sent = payload(size, phase); c.sendto(sent, (WAN_SERVER, port)); reply, peer = c.recvfrom(4096)
            assert peer[:2] == (WAN_SERVER, port) and reply == sent, (peer, len(reply)); print(f'client return size={size} sha256={hashlib.sha256(reply).hexdigest()[:16]}', flush=True)
elif mode == 'capture':
    interface, marker = sys.argv[3], sys.argv[4]; received = {}
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as reader:
        reader.bind((interface, 3)); reader.settimeout(0.5); Path(marker).touch(exist_ok=False); until = time.monotonic() + 10
        while time.monotonic() < until:
            try: frame = reader.recv(4096)
            except TimeoutError: continue
            if len(frame) < 62 or frame[12:14] != b'\x86\xdd': continue
            ip6 = frame[14:]
            if ip6[6] != 44: continue
            assert ip6[40] == 17
            offset_flags = int.from_bytes(ip6[42:44], 'big'); more = bool(offset_flags & 1); offset = (offset_flags >> 3) * 8
            src, dst = str(ipaddress.IPv6Address(ip6[8:24])), str(ipaddress.IPv6Address(ip6[24:40]))
            received.setdefault((src, dst, int.from_bytes(ip6[44:48], 'big')), {})[offset] = (more, len(ip6) - 48)
    for (src, dst, ident), fragments in sorted(received.items()):
        for offset, (more, length) in sorted(fragments.items()): print(f'wan fragment src={src} dst={dst} id={ident} offset={offset} more={int(more)} length={length}')
    assert received, 'no IPv6 fragments observed'
    outbound = {k: f for k, f in received.items() if k[1] == WAN_SERVER}
    assert outbound and all(src == TRANSLATED for (src, dst, _), _ in outbound.items()), received
    assert all(len(f) == 2 and sum(l for _, l in f.values()) == 2448 and max(o for o, _ in f.items()) == 1448 for f in outbound.values()), received
    print(f'outbound fragmented datagrams with translated source: {len(outbound)}; reply fragments also observed: {len(received) - len(outbound)}')
    Path(marker + '.done').touch()
elif mode == 'run':
    import subprocess
    run = lambda a: subprocess.run(a, check=True, capture_output=True, text=True)
    subprocess.run(['ip', '-n', 'r297-wan', 'addr', 'add', '2001:db8:235:237::77/128', 'dev', 'lo'], capture_output=True)
    run(['ip', '-6', 'route', 'replace', '2001:db8:235:237::77/128', 'via', '2001:db8:235:237::2', 'dev', 'y289wan', 'metric', '100'])
    run(['ip', '-n', 'r297-v6', '-6', 'route', 'replace', '2001:db8:235:237::77/128', 'via', GW_LAN, 'dev', 'vlan235'])
    run(['ip', '-n', 'r297-wan', '-6', 'route', 'replace', '2001:db8:235::20/128', 'via', WAN_GW, 'dev', 'upstream'])
    print('forwarding v4/v6:', open('/proc/sys/net/ipv4/ip_forward').read().strip(), open('/proc/sys/net/ipv6/conf/all/forwarding').read().strip(), flush=True)
    port = 22000 + int(time.time()) % 5000; base = '/srv/yofc-r321b/'
    cap = subprocess.Popen(['ip', 'netns', 'exec', 'r297-wan', 'python3', __file__, 'capture', phase, 'upstream', base + f'cap-{phase}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(1)
    srv = subprocess.Popen(['ip', 'netns', 'exec', 'r297-wan', 'python3', __file__, 'server', phase, str(port), base + f'srv-{phase}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(1)
    cli = subprocess.run(['ip', 'netns', 'exec', 'r297-v6', 'python3', __file__, 'client', phase, str(port)], capture_output=True, text=True)
    out = cli.stdout + cli.stderr; srv.wait(timeout=15); cap.wait(timeout=15)
    print(out, srv.stdout.read(), cap.stdout.read(), flush=True)
    assert cli.returncode == 0 and srv.returncode == 0 and cap.returncode == 0, (cli.returncode, srv.returncode, cap.returncode)
