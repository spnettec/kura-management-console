"""Group 9 policies on a release VM: empty newest snapshot, external pid in the snapshot, contradictory values."""
import copy, hashlib, json, os, subprocess, sys, time
from pathlib import Path
import xml.etree.ElementTree as ET
mode = sys.argv[1]
def sh(cmd): return subprocess.run(['bash', '-c', cmd], capture_output=True, text=True).stdout.strip()
def session(phase, body=None):
    out = subprocess.run(['bash', 'session.sh', phase] + ([body] if body else []), capture_output=True, text=True)
    st = [l for l in out.stderr.splitlines() if l.startswith('put-')]
    return st[-1].split('\t')[1] if st else None
def rest(name, method, path, body=None, raw=False):
    """Call a Core REST endpoint with the session of phase `name` (login first)."""
    session(name)
    hdr = open(f'rest-xsrf-header-{name}').read().strip()
    data = [] if body is None else ['--data-binary', json.dumps(body)]
    out = subprocess.run(['curl', '-sk', '-X', method, '-b', f'rest-cookie-{name}', '-H', hdr, '-H', 'Content-Type: application/json', *data,
                          f'https://127.0.0.1{path}'], capture_output=True, text=True).stdout
    return out if raw else (json.loads(out) if out.strip().startswith(('{', '[')) else out)
REAL = [p for p in Path('/opt/eclipse/kura/user/snapshots').glob('snapshot_*.xml') if p.name == 'snapshot_1796551451102.xml'][0]  # the restored copy of the last real snapshot
def snapshots():
    return sorted(Path('/opt/eclipse/kura/user/snapshots').glob('snapshot_*.xml'), key=lambda p: int(p.stem.split('_')[1].split('.')[0]))
def newest(): return snapshots()[-1]
def network_digest():
    session('cold'); b = json.load(open('read-cold.json'))
    p = next(c['properties'] for c in b['configs'] if c['pid'].endswith('admin.NetworkConfigurationService'))
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:16]
def state(label):
    kura = sh('systemctl is-active kura'); https = sh('curl -k -s -o /dev/null -w "%{http_code}" --max-time 5 https://127.0.0.1/')
    prof = sh("nmcli -t -f NAME,DEVICE,STATE con show | grep -E 'y289.*:activated$' | wc -l").strip()
    dhcp = sh('systemctl is-active kura-dhcp'); dns = sh('ss -H -ltn "( sport = :53 )" | wc -l').strip()
    fw = sh("iptables -t nat -S | grep -c MASQUERADE; iptables -S | grep -c 'dport 67'").replace('\n', '/')
    ids = [p.name for p in snapshots()]
    print(f'[{label}] kura={kura} https={https} activated-y289={prof} dhcp={dhcp} dns53={dns} nat/open={fw} snapshots={ids[-4:]} newest={ids[-1]}', flush=True)
    if https not in ('200', '302'):
        print('  HTTPS not answering: REST read-backs skipped (session.sh would wait)', flush=True); return []
    pids = rest('reject', 'GET', '/services/configuration/v2/configurableComponents')
    pidlist = pids if isinstance(pids, list) else (pids.get('pids', []) if isinstance(pids, dict) else [])
    print(f'  networkDigest={network_digest()} pids={len(pidlist)} hasExternal={"org.example.not.installed" in pidlist} hasFactory={"r341-ext-factory" in pidlist}', flush=True)
    return pidlist
def take_snapshot(name):
    r = rest(name, 'POST', '/services/configuration/v2/snapshots/_write', {}); print('snapshot ->', str(r)[:120], flush=True); time.sleep(2); return newest()
def write_snapshot(src, mutate, tag):
    tree = ET.parse(src); root = tree.getroot(); mutate(root)
    ns = root.tag.split('}')[0] + '}'
    out = Path(f'/tmp/{tag}.xml'); tree.write(out, encoding='UTF-8', xml_declaration=True)
    ts = int(time.time() * 1000); dst = Path(f'/opt/eclipse/kura/user/snapshots/snapshot_{ts}.xml')
    text = out.read_text()
    subprocess.run(['install', '-o', 'kurad', '-g', 'kurad', '-m', '0600', '/dev/stdin', str(dst)], input=text, text=True, check=True)
    assert newest() == dst, [p.name for p in snapshots()[-3:]]
    print(f'wrote {dst.name} from {src.name} ({tag}); root children={len(list(root))}', flush=True); return dst
def clock_port():
    r = rest('after', 'POST', '/services/configuration/v2/configurableComponents/configurations/byPid', {'pids': ['org.eclipse.kura.clock.ClockService']}, raw=True)
    try:
        b = json.loads(r); cs = b.get('configs') or b.get('components') or []
        c = next(x for x in cs if x.get('pid') == 'org.eclipse.kura.clock.ClockService'); return c['properties'].get('clock.ntp.port')
    except Exception as e:
        return f'unparsed {str(r)[:200]}'
if mode == 'state': state(sys.argv[2])
elif mode == 'take': take_snapshot('fresh'); state('after-take')
elif mode == 'empty':
    src = newest(); tree = ET.parse(src); root = tree.getroot()
    for child in list(root): root.remove(child)
    write_snapshot(src, lambda r: [r.remove(c) for c in list(r)], 'empty')
elif mode == 'external':
    src = REAL
    def mutate(root):
        ns = root.tag.split('}')[0] + '}'
        cfg = ET.SubElement(root, f'{ns}configuration'); cfg.set('pid', 'org.example.not.installed')
        p = ET.SubElement(cfg, f'{ns}property'); p.set('array', 'false'); p.set('encrypted', 'false'); p.set('name', 'some.value'); p.set('type', 'String')
        ET.SubElement(p, f'{ns}value').text = 'kept-for-later'
    write_snapshot(src, mutate, 'external')
elif mode == 'wrong-type':
    src = REAL
    def mutate(root):
        ns = root.tag.split('}')[0] + '}'
        hit = 0
        for cfg in root.iter(f'{ns}configuration'):
            if cfg.get('pid') == 'org.eclipse.kura.clock.ClockService':
                for p in cfg.iter(f'{ns}property'):
                    if p.get('name') == 'clock.ntp.port':
                        p.set('type', 'String'); [p.remove(v) for v in list(p)]; ET.SubElement(p, f'{ns}value').text = 'abc'; hit += 1
        print('clock.ntp.port entries rewritten:', hit, flush=True)
    write_snapshot(src, mutate, 'wrongtype')
elif mode == 'factory-wrong':
    src = REAL
    def mutate(root):
        ns = root.tag.split('}')[0] + '}'
        cfg = ET.SubElement(root, f'{ns}configuration'); cfg.set('pid', 'r341-ext-factory')
        for name, typ, val in (('service.factoryPid', 'String', 'org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport'), ('broker-url', 'String', 'mqtt://127.0.0.1:1/'),
                               ('keep-alive', 'String', 'abc'), ('kura.service.pid', 'String', 'r341-ext-factory')):
            p = ET.SubElement(cfg, f'{ns}property'); p.set('array', 'false'); p.set('encrypted', 'false'); p.set('name', name); p.set('type', typ)
            ET.SubElement(p, f'{ns}value').text = val
    write_snapshot(src, mutate, 'factorywrong')
elif mode == 'restore-newest':
    src = [p for p in snapshots() if p.name == 'snapshot_1796550955036.xml'][0]
    write_snapshot(src, lambda r: None, 'restore')
elif mode == 'snapshot-content':
    src = newest(); t = src.read_text()
    print(src.name, 'hasExternal=', 'org.example.not.installed' in t, 'hasFactory=', 'r341-ext-factory' in t, 'configs=', t.count('<esf:configuration ') + t.count('<configuration '), flush=True)
    r = rest('ports', 'GET', '/services/configuration/v2/configurableComponents/configurations', raw=True)
    print('clock.ntp.port via REST:', clock_port(), flush=True)
    print('clock config in REST:', 'clock.ntp.port' in r, [m for m in r.split('"') if 'ntp' in m][:6], flush=True)
    print('log:', sh("grep -iE 'not.installed|r341-ext-factory|ntp.port|Error creating|invalid|rename to .bad|Loading init' /var/log/kura.log | tail -8 | cut -c1-230"), flush=True)
elif mode == 'generic-wrong-type':
    body = {"configs": [{"pid": "org.eclipse.kura.clock.ClockService", "properties": {"clock.ntp.port": {"type": "STRING", "value": "abc"}}}], "takeSnapshot": False}
    session('ready'); hdr = open('rest-xsrf-header-ready').read().strip()
    out = subprocess.run(['curl', '-sk', '-X', 'PUT', '-o', 'generic-wrong.json', '-w', '%{http_code}', '-b', 'rest-cookie-ready', '-H', hdr, '-H', 'Content-Type: application/json',
                          '--data-binary', json.dumps(body), 'https://127.0.0.1/services/configuration/v2/configurableComponents/configurations/_update'], capture_output=True, text=True).stdout
    print('generic REST PUT clock.ntp.port="abc" ->', out, open('generic-wrong.json').read()[:300], flush=True)
    print('clock.ntp.port now:', clock_port(), flush=True)
elif mode == 'rollback':
    target = sys.argv[2]
    r = rest('change', 'POST', '/services/configuration/v2/snapshots/byId/_rollback', {'id': int(target)}, raw=True)
    print(f'rollback to {target} ->', str(r)[:200], flush=True); time.sleep(5)
