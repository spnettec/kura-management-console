#!/usr/bin/env python3
"""R301: owned gateway gets an IPv6 WAN through the delegated NM writer; fragmented IPv6 DNS reaches named; frozen-policy boundary."""
import json, os, re
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
OP = 'c01eaf01-0fde-4a20-acd6-9c370ceecd07'
# 1. writer transaction on the real NetworkManager (typed ipv6 edit), edit boot ca198c37
w = text('ipv6-wan.log')
assert "before ('disabled', '', '')" in w and "'state': 'PREPARED'" in w and "'writeEnabled': True" not in w
assert "'state': 'WAIT_CONFIRM', 'operationId': '" + OP + "'" in w and "tentative" in w
c = text('ipv6-confirm.log')
assert 'checkpoints before confirm ao 1 ' in c and f"'state': 'COMMITTED', 'operationId': '{OP}'" in c and f"'archived': '{OP}'" in c
receipt = json.loads(text(f'vm/writer/{OP}.receipt.json'))
assert receipt['state'] == 'COMMITTED' and receipt['operationId'] == OP and len(receipt['candidateDigest']) == 64
nat = json.loads(text('vm/writer/nat-confirmed.json'))
assert nat['operationId'] == OP and nat['nat'] == {'schemaVersion': 2, 'pairs': [{'lan': 'y289lan4', 'wan': 'y289wan'}]}
prepare = json.loads(text('vm/r301-ipv6-prepare.raw'))['result']
assert prepare['writeEnabled'] is True and prepare['state'] == 'PREPARED' and prepare['operationId'] == OP
assert text('vm/r301-boot.id').strip() == 'ca198c37-fe4b-4063-a863-5fad621f3007'
# 2. fragmented IPv6 DNS (2440-byte EDNS-padded UDP -> two fragments) reassembled and answered, before and after a cold boot
def fragments(log):
    t = text(log)
    for qtype, name in ((1, 'p-a.r297.test'), (28, 'p-aaaa.r297.test')):
        for size in (96, 2440):
            assert re.search(rf'client query {name} qtype={qtype} bytes={size} .*-> rcode=0 answer=\[\({qtype}, ', t), (log, name, size)
    pairs = re.findall(r'id=(\d+) offset=0 more=1 length=1448\nlan fragment src=2001:db8:235::20 dst=2001:db8:235::1 id=\1 offset=1448 more=0 length=1000', t)
    assert len(pairs) == 2, (log, len(pairs))
    return t
f1 = fragments('fragments.log'); f4 = fragments('after-boot.log')
assert 'upstream saw 4 queries' in f1 and text('vm/r301-upstream-queries-p1').count('from 198.51.100.1') == 4
# 3. LAN -> WAN IPv6 forwarding is dropped by the frozen owned policy, with system forwarding off and on
assert 'forward-kura counter before: packets 0' in f1 and 'raised to 1' in f1 and 'forward-kura counter after: packets 1' in f1
assert f1.count('client: no reply (timeout) to WAN-side target') == 2 and 'wan-side listener: nothing arrived' in f1 and 'restored to 0' in f1
# 4. Core firewall change refused in owned mode; confirmed revision and digest unchanged
r = text('firewall-refusal.log'); after = r.split('after:')[1]
assert 'PUT firewall.ipv6.nat (owned mode) -> HTTP 500' in r and 'UNSUPPORTED: explicit firewall transaction required' in r
assert "'firewall.ipv6.nat': ''" in after and "'firewall.agent.revision': '1'" in after
assert json.loads(text('vm/write-result-r301refuse.json'))['failures'][0]['message'].endswith('UNSUPPORTED: explicit firewall transaction required')
# 5. two owned cold boots after the edit: REBOUND, refused 0, IPv6 WAN address restored, DHCP/DNS and fragments again
o = text('cold-observe-boot2.log')
assert 'now 60491e5e-ec29-49cc-bde3-6e5ebe4463c9' in o and '"bootId":"60491e5e-ec29-49cc-bde3-6e5ebe4463c9","state":"REBOUND"' in o
assert 'refused=0 handover-refused=0' in o and 'same-root' in o and 'kura-y289wan-connection:y289wan:activated' in o
assert 'differs from the edit boot' in f4 and 'inet6 2001:db8:237::1/64' in f4 and '198.51.100.1/24' in f4
assert 'active active active active active active' in f4 and 'v6 forward accept: 11 (icmpv6 only)' in f4 and 'masquerade rules: 0' in f4
assert text('service-packets.log').count('from 198.51.100.1') == 4 and 'nameserver 198.51.100.2' in text('service-packets.log')
# 6. Core confirmed network view keeps ip6 disabled for the WAN: the takeover-time template is not rewritten by writer edits
v = text('core-view.log')
assert "'ip6.status': 'netIPv6StatusDisabled'" in v.split('y289wan')[1]
assert "{'error': 'FORBIDDEN'}" in text('template.log') and 'ip6' not in text('post-commit.log').split('Core journal')[0]
codes = {k: v for k, v in (line.split('\t') for line in text('exit-codes.tsv').splitlines() if '\t' in line)}
for label in ('relink', 'ipv6-confirm', 'fragments', 'firewall-refusal', 'post-commit', 'relink-cold', 'after-boot', 'service-packets', 'final-state', 'park', 'relink-cold2', 'cold-observe-boot2', 'park2'):
    assert codes[label] == '0', (label, codes[label])
print('R301: writer-confirmed IPv6 WAN (c01eaf01 COMMITTED), fragmented IPv6 DNS reassembled and answered before/after cold boot, '
      'LAN->WAN IPv6 dropped by the frozen owned policy (system forwarding off or on), Core firewall change UNSUPPORTED; two REBOUND cold boots; 5/12')
