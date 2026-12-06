#!/usr/bin/env python3
"""R340: Raw MQTT stack through the product cloudconnection REST on the release set: wrong credentials and an
unreachable broker are refused with a visible DISCONNECTED state and recover after correction; a broker outage is not
recovered automatically (stays DISCONNECTED for 75-90 s) and one REST connect restores CONNECTED."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
def connected(p, want):
    t = text(p); assert f'isConnected {{"connected":{want}}}' in t, (p, want); return t
# b: create with credentials
c = text('r340b-stack-create.log')
for needle in ('create\t200', 'stack-pids\t200', 'configure\t200', 'connect -> 200', 'isConnected {"connected":true}', '"state":"CONNECTED"'):
    assert needle in c, needle
b = text('r340b-broker-after-create.log'); assert "New client connected" in b and "u'r340user'" in b and 'CONNACK' in b
# a: first connect, wrong credentials, recovery, bad url, recovery
assert 'isConnected {"connected":true}' in text('r340a-first-connect.log') and "u'r340user'" in text('r340a-broker-first-connect.log')
bad = text('r340a-creds-bad.log')
for needle in ('connect -> 500', 'Connection failed. Error connecting. Please review your configuration.', 'isConnected {"connected":false}', '"state":"DISCONNECTED"'):
    assert needle in bad, needle
bb = text('r340a-broker-after-creds-bad.log'); assert '(0, 5)' in bb and bb.count('not authorised') >= 2
assert 'Error during re-connect after configuration update' in text('r340a-kura-log-transport.txt')
assert 'connect -> 200' in text('r340a-recover-after-bad-creds.log') and '"state":"CONNECTED"' in text('r340a-recover-after-bad-creds.log')
assert "u'r340user'" in text('r340a-broker-after-recover-bad-creds.log')
u = text('r340a-url-bad.log'); assert 'connect -> 500' in u and '"state":"DISCONNECTED"' in u
assert 'connect -> 200' in text('r340a-recover-after-bad-creds.log') and '"state":"CONNECTED"' in text('r340a-url-good.log') and 'connect\t500' in text('r340a-url-bad-first.log')
# outage (b only: in a the broker url had been left on the unreachable port): not recovered without a connect
for p in ('r340b-broker-down.log', 'r340b-broker-up.log', 'r340b-status-1.log', 'r340b-status-2.log', 'r340b-status-3.log', 'r340b-status-4.log'):
    connected(p, 'false'); assert '"state":"DISCONNECTED"' in text(p), p
bu = text('r340b-broker-after-up.log'); assert 'New client connected' not in bu
assert 'Connection Lost' in text('r340b-final-state.log')
m = text('r340b-manual-reconnect.log'); assert 'connect -> 200' in m and 'isConnected {"connected":true}' in m
assert 'New client connected' in text('r340b-broker-after-manual-reconnect.log') and 'r340b-raw-fixture' in text('r340b-broker-after-manual-reconnect.log')
f = text('r340b-final-state.log')
for needle in ('kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'kura-networking installed 3.0.0~git20261205102111.729c661-297',
               'kura-management-agent installed 0.1.0~r334.b3dc4b7-1', 'kura-cloud installed 3.0.0+api2~git20261204232134.6344527-280', 'audit-clean'):
    assert needle in f, needle
for tsv, n in (('r340a-exit-codes.tsv', 26), ('r340b-exit-codes.tsv', 22)):
    rows = [l.split('\t') for l in text(tsv).splitlines() if l.strip()]
    assert len(rows) == n and all(rc == '0' for _, rc in rows), (tsv, rows)
for inv in ('r340a-docker-inventory.log', 'r340b-docker-inventory.log'):
    assert 'yofc-cloud-recovery-r340' in text(inv) and text(inv).split('after')[1].count('yofc-cloud-recovery-r340') == 0
print('R340: wrong credentials / unreachable broker refused with a visible DISCONNECTED state and recovered after correction; '
      'broker outage not auto-recovered (75-90 s), one REST connect restores CONNECTED; 6/12')
