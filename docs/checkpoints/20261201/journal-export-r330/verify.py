#!/usr/bin/env python3
"""R330: on the release set (Core a04b2f5, GWT e03c807) a real browser session downloads the device logs through the typed
journal export: two kura-journal-export@ instances (uid kura-journal-export, zero caps) produce kura_journal.log and system_journal.log."""
import json, os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
m = json.load(open(os.path.join(here, 'evidence/archive-manifest.json')))
names = {e['name']: e for e in m['entries']}
assert m['archive'] == 'Kura_Logs.zip' and m['bytes'] == 151739
for needle in ('kura_journal.log', 'system_journal.log', 'kura.log', 'kura-audit.log', 'kura-console.log', 'dpkg.log', 'bootstrap.log'):
    assert needle in names, needle
assert names['system_journal.log']['lines'] > 10000 and names['kura_journal.log']['lines'] > 50 and names['kura.log']['lines'] > 400
pins = {row.split('\t')[0]: row.split('\t') for row in text('control/input-pins.tsv').splitlines() if row.strip()}
i = text('install.log'); assert '== install done ==' in i and f"PACKAGE-PAIR core={pins['core'][1]} agent={pins['agent'][1]}" in i
v = text('vm-side2.log')
for needle in ('kura-core 6.0.0+api2~git20261205025458.a04b2f5-1', 'kura-management-ui 3.0.0+api2~git20261203075433.e03c807-1',
               '2 kura-journal-export@N.service: Deactivated successfully.', 'Kura read-only journal export (PID', '/UID 999',
               'User=kura-journal-export Group=kura-journal-export NoNewPrivileges=yes CapabilityBoundingSet= AmbientCapabilities= ProtectSystem=strict',
               'Main 14939 NRestarts 0', 'UI Log Download - Success - Download device logs', 'audit-end'):
    assert needle in v, needle
assert 'UNSAFE' not in v and 'UNAUTHORIZED' not in v
assert sorted(os.listdir(os.path.join(here, 'evidence/screenshots'))) == sorted(['gwt-after-download.png', 'gwt-console.png', 'gwt-device.png', 'gwt-discover.png', 'gwt-system-logs.png', 'gwt-after-login.png'])
print('R330: browser login (forced password change) -> Device > System Logs > Download -> Kura_Logs.zip with kura_journal.log and system_journal.log from two '
      'zero-capability kura-journal-export workers; audit "UI Log Download - Success"; 5/12')
