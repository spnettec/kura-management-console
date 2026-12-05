#!/usr/bin/env python3
"""R315: a reboot (Kura starting before its NM devices exist) flips the review to UNSUPPORTED/INTERNAL; restarting Kura after the devices exist restores it."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
t = text('time-check.log'); assert '{"result": {"preparationSource"' in t
s = text('socket-hypothesis-r312.log'); assert 'active active' in s and '{"error": "UNSUPPORTED"}' in s
f = text('reboot-flip-r314.log'); assert 'inactive' in f and '{"error": "UNSUPPORTED"}' in f
r = text('relink-after-reboot.log'); assert 'services: active,active,active,active' in r and '{"error": "INTERNAL"}' in r
u = text('upstream-after-reboot.log'); assert u.count('INTERNAL') >= 6
k = text('kura-restart-after-relink.log'); assert 'services active,active,active' in k and k.count('{"result": {"preparationSource"') >= 1 and 'sult": {"preparationSource"' in k
print('R315: reboot -> UNSUPPORTED; relink (services back) -> INTERNAL; Kura restart after devices exist -> pass; root cause of R303-R310; 5/12')
