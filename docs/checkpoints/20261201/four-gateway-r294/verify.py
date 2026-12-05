"""Cold-check R294: the current-candidate four-machine run reached the first enrollment and was blocked by the host route, not the product."""
from pathlib import Path
import json
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
m = json.loads(text('gateway-manifest.json'))
assert m['core']['sha256'].startswith('563cf2f1') and m['core']['revision'].startswith('a04b2f5') and m['agent']['revision'].startswith('017f799')
assert m['console']['image'].startswith('sha256:1263304717f8') and m['console']['revision'].startswith('fd1f9063')
steps = text('run4-steps.tsv')
import re
for needle in (r'OK\s+wipe', r'OK\s+ca', r'OK\s+console', r'OK\s+install-yofc-gw-1', r'FAIL\s+enroll-yofc-gw-1'):
    assert re.search(needle, steps), needle
assert 'consoleImage=sha256:1263304717f8' in steps and 'coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa' in steps
install = text('run4-logs/install-yofc-gw-1.log')
assert install.count(': OK') >= 6 and 'PACKAGE-PAIR core=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agent=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a' in install
assert 'Error: GWT TLS connection timed out' in text('run4-gw-1-browser.log')
route = text('host-route-evidence.log')
for needle in ('destination: 192.168.0.0', 'gateway: 172.20.1.1', '192.168.0/16       172.20.1.1', 'gw-1 v4 https 000', 'gw-1 v6 https 000', 'gw-1 local https 302', '-A input-kura -p tcp -m tcp --dport 443 -j ACCEPT', 'sudo: a password is required'):
    assert needle in route, needle
assert 'address pools have been fully subnetted' in text('run1.log') and 'network docker_default not found' in text('run2.log') and 'console= postgres=yes' in text('run3.log')
print('R294: center (fd1f9063) and the first gateway six-package install passed with the current candidate; enrollment is blocked by a host route that sends 192.168.139.0/24 to the corporate gateway')
