"""R317: owned dual-WAN IPv4 UDP echo via primary, after primary L2 down (failover to backup), and after primary restore."""
import hashlib, json, selectors, socket, subprocess, sys, time
ENDPOINT, LAN, WAN = '203.0.114.77', '192.0.2.10', {'wan1': '198.51.100.1', 'wan2': '198.51.100.65'}
IFACE = {'wan1': 'y289wan', 'wan2': 'y289wan2'}
def ns(name, *a): return subprocess.run(['ip', 'netns', 'exec', name, *a], check=True, capture_output=True, text=True)
def route(target, iface):
    r = json.loads(subprocess.check_output(['ip', '-j', 'route', 'get', target, 'from', LAN, 'iif', 'y289lan4']))[0]
    assert r['dev'] == iface, r; return r
def serve(label, port, target, marker):
    with selectors.DefaultSelector() as poll, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind((ENDPOINT, port)); poll.register(s, selectors.EVENT_READ)
        open(marker, 'x').close(); seen = set(); deadline = time.monotonic() + 6
        while time.monotonic() < deadline and seen != set(WAN):
            for key, _ in poll.select(remaining := max(0, deadline - time.monotonic())):
                data, peer = key.fileobj.recvfrom(2048); wan = next(w for w, a in WAN.items() if a == peer[0]); seen.add(wan)
                key.fileobj.sendto(wan.encode() + b' ' + data, peer); print(json.dumps(dict(wan=wan, source=peer[0], echoed=True)), flush=True)
        assert target in seen, (target, seen)
        for w in WAN:
            assert (w in seen) == (w == target), seen
def client(label, port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as c:
        c.settimeout(4); c.bind((LAN, 0)); payload = f'R317|{label}'.encode() * 8; c.sendto(payload, (ENDPOINT, port)); reply, peer = c.recvfrom(2048)
        wan, _, data = reply.partition(b' '); assert data == payload, len(reply)
        print(json.dumps(dict(label=label, via=wan.decode(), echoVerified=True)), flush=True)
def check(label, target):
    port = 21000 + int(time.time()) % 5000
    r4 = route(ENDPOINT, IFACE[target]); print(json.dumps(dict(label=label, route=r4)), flush=True)
    marker = f'/srv/yofc-r321b/srv-{label}'
    proc = subprocess.Popen(['ip', 'netns', 'exec', 'r297-wan', 'python3', __file__, 'server', label, str(port), target, marker])
    try:
        deadline = time.monotonic() + 4
        while not os.path.exists(marker) and time.monotonic() < deadline: time.sleep(0.05)
        subprocess.run(['ip', 'netns', 'exec', 'r297-v4', 'python3', __file__, 'client', label, str(port)], check=True)
        assert proc.wait(timeout=8) == 0
    finally:
        if proc.poll() is None: proc.terminate(); proc.wait(timeout=3)
import os
if sys.argv[1] == 'server': serve(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])
elif sys.argv[1] == 'client': client(sys.argv[2], int(sys.argv[3]))
else:
    phase = sys.argv[1]
    if phase == 'fixture':
        run = lambda a: subprocess.run(a, check=True)
        subprocess.run(['ip','-n','r297-wan','addr','add','203.0.114.77/32','dev','lo'], capture_output=True); subprocess.run(['ip','-n','r297-v4','addr','add','192.0.2.10/24','dev','wire4'], capture_output=True)
        run(['ip','-n','r297-v4','route','replace','203.0.114.77/32','via','192.0.2.1','dev','wire4'])
        run(['ip','-n','r297-wan','route','replace','192.0.2.10/32','via','198.51.100.1','dev','upstream'])
        subprocess.run(['ip','route','replace','203.0.114.77/32','via','198.51.100.2','dev','y289wan','metric','100'], check=True)
        run(['ip','route','replace','203.0.114.77/32','via','198.51.100.66','dev','y289wan2','metric','200'])
        run(['ip','-n','r297-wan','route','replace','198.51.100.65/32','dev','upstream2'])
        print('fixture ok')
    elif phase == 'primary-down': subprocess.run(['ip', 'link', 'set', 'y289wan', 'down'], check=True); time.sleep(3); print('primary down; nm state:', subprocess.check_output(['nmcli', '-g', 'GENERAL.STATE', 'device', 'show', 'y289wan'], text=True).strip())
    elif phase == 'primary-up':
        subprocess.run(['ip', 'link', 'set', 'y289wan', 'up'], check=True)
        for _ in range(30):
            if subprocess.check_output(['nmcli', '-g', 'GENERAL.STATE', 'device', 'show', 'y289wan'], text=True).strip().startswith('100'): break
            time.sleep(1)
        subprocess.run(['ip','route','replace','203.0.114.77/32','via','198.51.100.2','dev','y289wan','metric','100'], check=True)
        print('primary up; nm state:', subprocess.check_output(['nmcli', '-g', 'GENERAL.STATE', 'device', 'show', 'y289wan'], text=True).strip())
    else: check(phase, 'wan1' if phase.startswith('primary') else 'wan2')
