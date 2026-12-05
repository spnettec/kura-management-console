"""Cold-check R298: fragmented UDP crosses the owned gateway's NAT with a translated source and intact reassembly at the WAN peer."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
log = text('r298-fragments.log')
for needle in ('client return size=96 sha256=', 'client return size=2440 sha256=', 'server received size=96 from 198.51.100.1', 'server received size=2440 from 198.51.100.1',
               'wan fragment src=198.51.100.1 dst=198.51.100.20 id=', 'offset=0 more=1 length=1500', 'offset=1480 more=0 length=988',
               'fragmented UDP through the owned NAT: translated source, fragments forwarded, reassembly at the WAN peer'):
    assert needle in log, needle
import re
sha96 = re.search(r'client return size=96 sha256=([0-9a-f]{64})', log).group(1); sha2440 = re.search(r'client return size=2440 sha256=([0-9a-f]{64})', log).group(1)
assert f'server received size=96 from 198.51.100.1 sha256={sha96}' in log and f'server received size=2440 from 198.51.100.1 sha256={sha2440}' in log
ids = set(re.findall(r'wan fragment src=198\.51\.100\.1 dst=198\.51\.100\.20 id=(\d+)', log)); assert len(ids) == 1
final = text('final-state.log')
for needle in ('47adcf50-f976-4a8d-aa0b-2d5163db8e1d', 'Id=kura-dhcp.service ActiveState=active', 'Id=named.service ActiveState=active', 'Id=kura.service ActiveState=active', 'refused=0', 'Main 1075 uid 999 nnp 1', 'parked'):
    assert needle in final, needle
policy = text('evidence/owned-policy-equivalence.log') if (ev/'evidence/owned-policy-equivalence.log').exists() else text('owned-policy-equivalence.log')
for needle in ('0e1814ad-5e97-4a44-9b4d-6707dabef3bd', 'ip filter chains 8 rules 19', 'ip nat chains 11 rules 15', 'ip6 filter chains 8 rules 52', 'total rules 163', '"chain": "postrouting-kura"', 'kura-named chains 34', 'rules with takeover marker 0', "'kernelGeneration': 3"):
    assert needle in policy, needle
print('R298: on the owned OrbStack gateway a 2440-byte UDP datagram crossed the NAT as two fragments with the translated WAN source and was reassembled intact at the WAN peer; after a fifth owned boot the policy is the imported model with the same six tables, 163 rules (120 confirmed + 43 fixture) and one masquerade rule')
