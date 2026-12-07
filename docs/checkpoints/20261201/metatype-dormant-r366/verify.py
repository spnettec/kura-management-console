#!/usr/bin/env python3
"""R366: comparison on the release set. Of the 38 Kura definition documents all but the two H2 ones are in bundles
that are ACTIVE after startup and are registered; the H2 provider is the only bundle with definitions that stays
STARTING (lazy, its DbService component is delayed, nothing consumes it at startup). Four tracked instances have
no definition and REST _update answers 200 without applying for all four; once a consumer activates the H2
provider, both H2 definitions are registered and the update of the default H2 instance applies. Read-only."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8').read()


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert {label for label, rc in rows if rc != '0'} == {'diag-baseline', 'probe-request'}
assert len(rows) == 17 and len([label for label, rc in rows if rc == '0']) == 15

before = json.load(open(os.path.join(ev, 'guest', 'diag-baseline.json')))
after = json.load(open(os.path.join(ev, 'guest', 'diag-after.json')))
kura = lambda doc: [r for r in doc['rows'] if r['bundle'] != 'org.apache.felix.fileinstall']  # noqa: E731
assert len(kura(before)) == 38
assert sorted(r['definition'] for r in kura(before) if r['registered'] == 'NO') == ['org.eclipse.kura.core.db.H2DbServer', 'org.eclipse.kura.core.db.H2DbService']
assert sorted(r['definition'] for r in kura(after) if r['registered'] == 'NO') == []
assert all(r['state'] == 'ACTIVE' for r in kura(before) if r['registered'] == 'yes')
h2 = [r for r in kura(before) if r['bundle'] == 'org.eclipse.kura.db.h2db.provider']
assert len(h2) == 2 and all(r['state'] == 'STARTING' and r['lazy'] for r in h2)
assert {c['name'].split('.')[-1]: c['immediate'] for c in h2[0]['components']} == {'H2DbService': 'false', 'H2DbServer': 'true'}
lazy_rows = {r['bundle']: r for r in kura(before) if r['lazy']}
assert len(lazy_rows) == 22 and sum(1 for r in lazy_rows.values() if r['state'] == 'ACTIVE') == 21   # H2 is the one left
delayed = sorted({'%s@%s' % (c['name'].split('.')[-1], b) for b, j in before['jars'].items() if j['lazy'] for c in j['components'] if c['immediate'] != 'true'})
assert 'H2DbService@org.eclipse.kura.db.h2db.provider' in delayed and 'CloudConnectionStatusService@org.eclipse.kura.core.status' in delayed
assert sorted((p['pid'], p['update_status'], p['applied']) for p in before['probes']) == [
    ('org.eclipse.kura.cloud.CloudService', 200, False), ('org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport', 200, False),
    ('org.eclipse.kura.data.DataService', 200, False), ('org.eclipse.kura.db.H2DbService', 200, False)]
assert all(p['class'] == 'no definition shipped in any jar' for p in before['probes'][:3]) and before['probes'][3]['class'] == 'definition shipped, provider dormant'
assert before['bundles']['org.eclipse.kura.db.h2db.provider'] == 'STARTING' and after['bundles']['org.eclipse.kura.db.h2db.provider'] == 'ACTIVE'
assert after['h2'] == {'update_status': 200, 'applied': True, 'definition': True,
                       'properties': ['db.checkpoint.interval.seconds', 'db.connection.pool.max.size', 'db.connector.url', 'db.defrag.interval.minutes',
                                      'db.user', 'kura.service.pid', 'r.diag.marker', 'service.factoryPid', 'service.pid']}
assert sorted((p['pid'], p['update_status'], p['applied']) for p in after['probes']) == [
    ('org.eclipse.kura.cloud.CloudService', 200, False), ('org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport', 200, False),
    ('org.eclipse.kura.data.DataService', 200, False)]
assert 'no definition shipped in any jar' not in json.dumps(after['jars'])
names = ('org.eclipse.kura.data.DataService', 'org.eclipse.kura.cloud.CloudService', 'org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport')
assert not [c['name'] for j in before['jars'].values() for c in j['components'] if c['name'] in names]
assert not [b for b in before['bundles'] if 'cloud.base' in b or b.endswith('core.data')]
text = log('diag-baseline-2.log')
for needle in ("bundles with definitions and a lazy activation policy: ACTIVE 57", "not ACTIVE 2 ['org.eclipse.kura.core.status', 'org.eclipse.kura.db.h2db.provider']",
               'update=200 applied=False'):
    assert needle in text, needle
assert text.count('update=200 applied=False') == 4
text = log('diag-after.log')
for needle in ("bundles with definitions and a lazy activation policy: ACTIVE 58", "not ACTIVE 1 ['org.eclipse.kura.core.status']",
               'H2 provider bundle state: ACTIVE; definition returned: True; _update=200; marker applied=True'):
    assert needle in text, needle
assert text.count('update=200 applied=False') == 3
logtext = log('guest', 'var', 'log', 'kura.log')
assert 'UpdatingConfiguration ignored as OCD for pid org.eclipse.kura.db.H2DbService cannot be found' in logtext
for needle in ('Java Main ', 'Recovery HTTPS 200'):
    assert needle in log('installed-main.log') and needle in log('main-after.log')
content_removed = log('container-removed.log')
for needle in ('removed container yofc-metatype-dormant-r366-20261207', 'no container of this round is running', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in content_removed, needle
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R366: on the release set the H2 provider is the only bundle with definitions that stays STARTING; every other '
      'definition is in an ACTIVE bundle and registered; four tracked instances without a definition accept a 200 '
      'update that is not applied, and the H2 ones apply once the provider is active; 6/12')
