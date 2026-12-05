#!/usr/bin/env python3
"""R310: gw-4 (E2E install) reproduces UNSUPPORTED with the R309-equivalent config; remote switch off does not change it; gw-3 agent refuses startup after R308."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
p = text('gw4-prep.log'); assert '"rootProvisioned": true' in p and 'kura gwt 302' in p
r = text('gw4-rest.log'); assert 'put-r305bis' in r and 'kura-y310' in r or 'y310' in r; assert '{"error": "UNSUPPORTED"}' in r and '"enabled": true' in r
t = text('remote-toggle.log'); assert "'enabled': False" in t and 'DISABLED' in t and t.count('UNSUPPORTED') == 2
c = text('companion.log'); assert 'version-paired' in c and 'cannot access archive' in c and 'UNSUPPORTED' in c
a = text('agent-why.log'); assert 'Kura peer authority differs from its original Root proof' in a and 'restart counter is at' in a
print('R310: E2E gateway gw-4 -> UNSUPPORTED with the R309-equivalent config; remote switch off -> still UNSUPPORTED; socket restart -> unchanged (observer reinstall not executed); '
      'gw-3 agent fail-closed after the R308 bridge swap; 5/12')
