"""Group 9 on a Kura without the Agent: missing, ghost and empty configuration in the newest snapshot, then a real boot."""
import json, subprocess, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path
mode = sys.argv[1]
def sh(cmd): return subprocess.run(['bash', '-c', cmd], capture_output=True, text=True).stdout.strip()
def session(phase, body=None):
    out = subprocess.run(['bash', 'session.sh', phase] + ([body] if body else []), capture_output=True, text=True)
    st = [l for l in out.stderr.splitlines() if l.startswith('put-')]
    return st[-1].split('\t')[1] if st else None
def rest(name, method, path, body=None, raw=False):
    session(name)
    hdr = open(f'rest-xsrf-header-{name}').read().strip()
    data = [] if body is None else ['--data-binary', json.dumps(body)]
    out = subprocess.run(['curl', '-sk', '-X', method, '-b', f'rest-cookie-{name}', '-H', hdr, '-H', 'Content-Type: application/json', *data, f'https://127.0.0.1{path}'], capture_output=True, text=True).stdout
    return out if raw else (json.loads(out) if out.strip().startswith(('{', '[')) else out)
def snapshots():
    return sorted(Path('/opt/eclipse/kura/user/snapshots').glob('snapshot_*.xml'), key=lambda p: int(p.stem.split('_')[1].split('.')[0]))
def newest(): return snapshots()[-1]
def take(name):
    r = rest(name, 'POST', '/services/configuration/v2/snapshots/_write', {}); time.sleep(2); Path('/srv/yofc-r345/real-snapshot.name').write_text(newest().name); return r
def real():
    name = Path('/srv/yofc-r345/real-snapshot.name').read_text().strip()
    return next((p for p in snapshots() if p.name == name), newest())
def by_pid(pid):
    r = rest('ports', 'POST', '/services/configuration/v2/configurableComponents/configurations/byPid', {'pids': [pid]}, raw=True)
    try:
        cs = json.loads(r).get('configs') or []
        c = next(x for x in cs if x.get('pid') == pid); return c['properties']
    except Exception:
        return f'<absent: {r[:80]}>'
def state(label):
    kura = sh('systemctl is-active kura'); https = sh('curl -k -s -o /dev/null -w "%{http_code}" --max-time 5 https://127.0.0.1/')
    prof = sh("nmcli -t -f NAME,DEVICE,STATE con show | grep -E 'y289.*:activated$' | wc -l").strip()
    dhcp = sh('systemctl is-active kura-dhcp'); fw = sh("iptables -t nat -S | grep -c MASQUERADE").strip()
    print(f'[{label}] kura={kura} https={https} activated-y289={prof} dhcp={dhcp} masq={fw} boot={sh("cat /proc/sys/kernel/random/boot_id")[:8]}', flush=True)
    if https in ('200', '302'):
        print('  clock:', {k: v for k, v in by_pid('org.eclipse.kura.clock.ClockService').items() if k in ('clock.ntp.port', 'clock.ntp.host', 'clock.ntp.enabled', 'clock.provider')} if isinstance(by_pid('org.eclipse.kura.clock.ClockService'), dict) else by_pid('org.eclipse.kura.clock.ClockService'), flush=True)
        pids = rest('reject', 'GET', '/services/configuration/v2/configurableComponents'); plist = pids.get('pids', []) if isinstance(pids, dict) else []
        print(f'  pids={len(plist)} hasExternal={"org.example.not.installed" in plist} hasFactoryInstance={"r345-f" in plist} hasGhostProfile={sh("nmcli -t -f NAME con show | grep -c y289ghost")} inputKura={sh("iptables -S input-kura 2>/dev/null | grep -c -- \"-j ACCEPT\"")} port443lan={sh("iptables -S input-kura 2>/dev/null | grep -c \\\"dport 443\\\"")}', flush=True)
    print('  log:', sh("grep -iE 'cannot accept|Invalid|required|Error creating|is created before|Failed|ERROR' /var/log/kura.log | grep -vE 'NMDbusConnector|Unable to apply' | tail -4 | cut -c1-210"), flush=True)
def write_snapshot(mutate, tag):
    tree = ET.parse(real()); root = tree.getroot(); mutate(root)
    out = Path(f'/tmp/{tag}.xml'); tree.write(out, encoding='UTF-8', xml_declaration=True)
    dst = Path(f'/opt/eclipse/kura/user/snapshots/snapshot_{int(time.time() * 1000)}.xml')
    subprocess.run(['install', '-o', 'kurad', '-g', 'kurad', '-m', '0600', '/dev/stdin', str(dst)], input=out.read_text(), text=True, check=True)
    assert newest() == dst; print(f'wrote {dst.name} from {real().name if False else Path("/srv/yofc-r345/real-snapshot.name").read_text().strip()} ({tag}); configurations={len(list(root))}', flush=True)
def cfg(root, pid):
    ns = root.tag.split('}')[0] + '}'
    return next((c for c in root.iter(f'{ns}configuration') if c.get('pid') == pid), None)
def holder(c):
    """The <properties> element that holds a configuration's property elements."""
    ns = c.tag.split('}')[0] + '}'
    h = next((x for x in c if x.tag == f'{ns}properties'), None)
    if h is None:
        h = ET.Element(f'{ns}properties'); c.insert(0, h)
    return h
def props_of(c): return {p.get('name'): p for p in holder(c) if p.tag.endswith('}property')}
def new_config(root, pid):
    ns = root.tag.split('}')[0] + '}'
    c = ET.SubElement(root, f'{ns}configuration'); c.set('pid', pid); ET.SubElement(c, f'{ns}properties'); return c
def set_prop(c, name, typ, value):
    ns = c.tag.split('}')[0] + '}'; p = props_of(c).get(name)
    if p is None:
        p = ET.SubElement(holder(c), f'{ns}property'); p.set('array', 'false'); p.set('encrypted', 'false'); p.set('name', name)
    p.set('type', typ)
    for v in list(p): p.remove(v)
    ET.SubElement(p, f'{ns}value').text = value
def value_of(p): return p.findtext(f'{p.tag.split("}")[0]}}}value') or ''
if mode == 'take': print('snapshot ->', take('fresh'), flush=True); state('baseline')
elif mode == 'state': state(sys.argv[2])
elif mode == 'ocd':
    r = rest('ports', 'GET', '/services/configuration/v2/configurableComponents/configurations', raw=True)
    d = json.loads(r); cs = d.get('configs') or []
    for c in cs:
        if c.get('pid') in ('org.eclipse.kura.clock.ClockService', 'org.eclipse.kura.net.admin.FirewallConfigurationService'):
            ads = ((c.get('definition') or {}).get('ads') or (c.get('definition') or {}).get('AD') or [])
            print(c['pid'], 'required:', [a.get('id') or a.get('Id') for a in ads if (a.get('required') or a.get('Required'))], 'of', len(ads), flush=True)
elif mode == 'missing':
    def mutate(root):
        c = cfg(root, 'org.eclipse.kura.clock.ClockService'); props = props_of(c)
        removed = 0
        for name in [n for n in props if n.startswith('clock.')]:
            holder(c).remove(props[name]); removed += 1
        print('clock properties removed:', removed, flush=True)
    write_snapshot(mutate, 'missing')
elif mode == 'ghost':
    def mutate(root):
        c = cfg(root, 'org.eclipse.kura.net.admin.NetworkConfigurationService'); props = props_of(c)
        source = real(); print('source', source.name, flush=True)
        print('net.interfaces before:', repr(value_of(props['net.interfaces'])), flush=True)
        for name in [n for n in props if n.startswith('net.interface.y289edit.')]:
            v = value_of(props[name]); print('  ', name, props[name].get('type'), repr(v), flush=True)
            if v == '': print('EMPTY SOURCE VALUE - fixture error:', ET.tostring(props[name], encoding='unicode')[:400], flush=True); sys.exit(3)
            set_prop(c, name.replace('y289edit', 'y289ghost'), props[name].get('type'), v)
        base = value_of(props['net.interfaces']).strip()
        # a distinct VLAN of its own: it must not collide with y289edit (parent y289trunk4, id 238)
        set_prop(c, 'net.interface.y289ghost.config.vlan.id', 'Integer', '240'); set_prop(c, 'net.interface.y289ghost.config.ip4.address', 'String', '203.0.113.129')
        if base == '': print('EMPTY net.interfaces - fixture error', flush=True); sys.exit(3)
        print('nm profiles for y289ghost before:', sh("nmcli -t -f NAME con show | grep -c y289ghost"), 'link:', sh("ip -br link | grep -c y289ghost"), flush=True)
        set_prop(c, 'net.interfaces', 'String', base + ',y289ghost')
        set_prop(c, 'net.interface.y289ghost.type', 'String', 'VLAN')
    write_snapshot(mutate, 'ghost')
elif mode == 'factory-missing':
    def mutate(root):
        ns = root.tag.split('}')[0] + '}'
        c = new_config(root, 'r345-f')
        for name, typ, val in (('service.factoryPid', 'String', 'org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport'), ('kura.service.pid', 'String', 'r345-f'), ('client-id', 'String', 'r345-partial')):
            set_prop(c, name, typ, val)
    write_snapshot(mutate, 'factorymissing')
elif mode == 'firewall-empty':
    def mutate(root):
        c = cfg(root, 'org.eclipse.kura.net.admin.FirewallConfigurationService'); props = props_of(c); removed = []
        for name in [n for n in props if n.startswith('firewall.')]:
            holder(c).remove(props[name]); removed.append(name)
        print('firewall properties removed:', removed, flush=True)
    write_snapshot(mutate, 'fwempty')
elif mode == 'external':
    def mutate(root):
        c = new_config(root, 'org.example.not.installed'); set_prop(c, 'some.value', 'String', 'kept-for-later')
    write_snapshot(mutate, 'external')
elif mode == 'factory-wrong':
    def mutate(root):
        c = new_config(root, 'r345-f')
        for name, typ, val in (('service.factoryPid', 'String', 'org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport'), ('kura.service.pid', 'String', 'r345-f'),
                               ('broker-url', 'String', 'mqtt://127.0.0.1:1/'), ('keep-alive', 'String', 'abc')):
            set_prop(c, name, typ, val)
    write_snapshot(mutate, 'factorywrong')
elif mode == 'retention':
    # Does a snapshot taken at run time still carry the external pid?
    print('snapshot ->', take('fresh'), flush=True); time.sleep(2)
    n = newest().read_text(); print('newest', newest().name, 'hasExternal=', 'org.example.not.installed' in n, flush=True)
    print('input-kura:', sh("iptables -S input-kura 2>/dev/null | grep -c -- '-j ACCEPT'"), sh("iptables -S input-kura 2>/dev/null | grep -oE 'dport [0-9]+' | paste -sd' '"), flush=True)
elif mode == 'external-read':
    print('external pid org.example.not.installed:', str(by_pid('org.example.not.installed'))[:200], flush=True)
elif mode == 'factory-read': print('factory instance r345-f:', str(by_pid('r345-f'))[:300], flush=True)
