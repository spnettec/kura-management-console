"""Capture real forwarding, translated tuples, and exact NAT-rule ownership."""
import json
from pathlib import Path
import subprocess
import time

root = Path('/srv/yofc-r128')
proof = Path("evidence/packets-run-3")
proof.mkdir(mode=0o700)
target = '198.18.128.8'
lan = Path('secondary').read_text().strip()
primary = Path('primary').read_text().strip()
wan_a = Path('wan').read_text().strip()
wan_b = Path('wan-b').read_text().strip()
nat_hash_file = Path('/var/lib/kura-management-nm-writer/nm/nat-confirmed.json')
confirmed = nat_hash_file.read_bytes()
assert len({lan, primary, wan_a, wan_b}) == 4

def cmd(*args):
    return subprocess.check_output(args, text=True).strip()

def main_route():
    return subprocess.check_output(['ip','-j','route','show','dev',primary])

def selected_path():
    return json.loads(cmd('ip','-j','route','get',target,'from','192.0.2.20','iif',lan))[0]

def save_nft(label):
    value = cmd('nft','-j','-a','-p','list','table','inet','yofc_nm')
    (proof / f'{label}-table.json').write_text(value + '\n')
    return json.loads(value)

def one(label, namespace, expected_dev, expected_source):
    selected = selected_path()
    print('PATH',label,json.dumps(selected,sort_keys=True),flush=True)
    assert selected['dev'] == expected_dev, selected
    with (proof / f'{label}.nft.trace').open('x') as evidence:
        monitor = subprocess.Popen(['stdbuf','-oL','nft','monitor','trace'], stdout=evidence, stderr=evidence)
        try:
            time.sleep(.3)
            assert monitor.poll() is None
            peer = subprocess.Popen(['ip','netns','exec',namespace,'python3','-B',str(root/'packet-peer.py'),'server',label],
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                assert peer.stdout.readline().strip() == 'ready'
                observed_client = cmd('ip','netns','exec','r128-lan','python3','-B',str(root/'packet-peer.py'),'client',label)
                peer_stdout, peer_stderr = peer.communicate(timeout=6)
                assert peer.returncode == 0, (peer.returncode, peer_stderr)
                observed_peer = json.loads(peer_stdout)
                observed = {'phase': label, 'route': selected, 'client': json.loads(observed_client), 'peer': observed_peer}
                (proof / f'{label}-packet.json').write_text(json.dumps(observed, sort_keys=True)+'\n')
                assert observed_peer['peerIp'] == expected_source, observed_peer
                time.sleep(.35)
            finally:
                if peer.poll() is None:
                    peer.terminate()
                peer.communicate(timeout=6)
        finally:
            if monitor.poll() is None:
                monitor.terminate()
            monitor.wait(timeout=6)
    rows = (proof / f'{label}.nft.trace').read_text().splitlines()
    observed['natRuleMatches'] = [line for line in rows if 'masquerade' in line.lower()]
    observed['agentRuleMatched'] = any('inet yofc_nm postrouting rule' in line for line in observed['natRuleMatches'])
    observed['legacyRuleMatched'] = any('ip nat postrouting-kura rule' in line for line in observed['natRuleMatches'])
    assert observed['natRuleMatches'], rows[-12:]
    (proof / f'{label}-packet.json').write_text(json.dumps(observed, sort_keys=True)+'\n')
    print('PACKET',json.dumps(observed, sort_keys=True),flush=True)
    return observed

assert main_route() == Path('evidence/primary-pre-config.json').read_bytes()
before = save_nft('before')
nft = f'''add table inet r128_packet_trace
add chain inet r128_packet_trace trace_ingress {{ type filter hook prerouting priority -301; policy accept; }}
add rule inet r128_packet_trace trace_ingress iifname "{lan}" ip saddr 192.0.2.20 ip daddr {target} udp dport 48728 meta nftrace set 1
'''
assert subprocess.run(['nft','list','table','inet','r128_packet_trace'], capture_output=True).returncode != 0
subprocess.run(['nft','-f','-'],input=nft,text=True,check=True)
try:
    first = one('primary-wan', 'r128-wan-a', wan_a, '198.51.100.10')
    print('NM disconnect', cmd('nmcli','--wait','15','device','disconnect',wan_a), flush=True)
    second = one('fallback-wan', 'r128-wan-b', wan_b, '203.0.113.10')
    print('NM reconnect',cmd('nmcli','--wait','20','connection','up','uuid',Path('wan.profile').read_text().strip(),'ifname',wan_a),flush=True)
    third = one('recovered-wan', 'r128-wan-a', wan_a, '198.51.100.10')
finally:
    subprocess.run(['nft','delete','table','inet','r128_packet_trace'],check=True)
assert save_nft('after') == before
assert nat_hash_file.read_bytes() == confirmed
assert main_route() == Path('evidence/primary-pre-config.json').read_bytes()
for dev in (lan,wan_a,wan_b):
    label = {'lan': lan, 'wan-a': wan_a, 'wan-b': wan_b}
    key = next(name for name, item in label.items() if item==dev)
    for interface, direction in ((dev,'egress'),('wire-'+key,'ingress')):
        print('PACKET PEER PATH',interface,direction,cmd('tc','-s','filter','show','dev',interface,direction),flush=True)
passed = all(row['agentRuleMatched'] for row in (first,second,third))
print('Agent-owned NAT packet hits on every phase:',passed,flush=True)
raise SystemExit(0 if passed else 18)
