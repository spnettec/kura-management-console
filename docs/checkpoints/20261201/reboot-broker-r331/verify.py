#!/usr/bin/env python3
"""R331: on the release Core (a04b2f5) the typed reboot broker cannot be driven by anything but Main itself: a client run with
Main's own uid and groups outside Main is refused before any request (UNPAIRED_INSTALLATION); no reboot, no operation, Main untouched."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
t = text('impostor.log')
boot = [l for l in t.splitlines() if l.startswith('boot-before')][0].split()[1]
for needle in ('Main 1279', 'uid=999(kurad) gid=986(kurad)', '982(kura-key-control)'):
    assert needle in t, needle
assert t.count('UNPAIRED_INSTALLATION') == 2 and "can't open file '/opt/eclipse/kura/bin/kura_reboot_broker.py': [Errno 13] Permission denied" in t
after = [l for l in t.splitlines() if l.startswith('boot-after')][0]
assert after.split()[1] == boot and 'NRestarts 0 active=active' in after
assert 'UNAUTHORIZED' not in t and 'Rebooting' not in t
assert t.rstrip().endswith('0')
print('R331: reboot broker on the release Core refuses a client with Main uid/groups that is not Main (UNPAIRED_INSTALLATION), nobody cannot read the helper; '
      'boot id, operation count (0) and Main unchanged; the in-JVM positive path (SystemAdminService.reboot) has no Core caller other than the cloud deployment handler; 5/12')
