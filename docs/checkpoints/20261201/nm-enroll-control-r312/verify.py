#!/usr/bin/env python3
"""R312: center enrollment (scheme A, remote CONNECTED) does not flip the handover review on a fresh release-set gateway."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
assert '== install done ==' in text('install.log')
b = text('review-before-enroll.log'); assert '{"result": {"preparationSource"' in b
c = text('console2.log'); assert 'login ok: admin at https://localhost:18443' in c and 'consoleImage=sha256:1263304717f8' in c
e = text('enroll8.log'); assert 'Identity accepted locally' in e and 'Kura CSR 6c9cbfef' in e
a = text('review-after-enroll.log'); assert '{"result": {"preparationSource"' in a and "'enabled': True, 'bound': True, 'connectionState': 'CONNECTED'" in a
print('R312: fresh release-set gateway passes the review before and after full scheme-A center enrollment (remote CONNECTED); enrollment excluded; 5/12')
