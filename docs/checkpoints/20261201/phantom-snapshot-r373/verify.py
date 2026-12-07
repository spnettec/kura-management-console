"""R373, read-only. The Core deb built from kura 9b62139d88 against the release Core deb; a fresh install of the
release set with that Core, read after the installation boot and after a cold boot: the three phantom factory
configurations are gone, everything else R366 measured is unchanged."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
REV = '9b62139d88609a667d60f661d5be66bef8db03c2'
DEB = 'afbe0446562a398f52bc28ca8955083a9123655ae8949a3122d8de052248e6d2  kura_6.0.0+api2~git20261207045339.9b62139-1_arm64.deb'
PH = ('org.eclipse.kura.data.DataService', 'org.eclipse.kura.cloud.CloudService', 'org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport')


def log(sub, *parts):
    return open(os.path.join(here, sub, 'evidence', *parts), encoding='utf-8', errors='replace').read()


rows = [line.split('\t') for line in log('deb-build', 'exit-codes.tsv').splitlines() if line]
assert [label for label, rc in rows] == ['build-support', 'core-reactor', 'core-deb'] and {rc for _, rc in rows} == {'0'}
assert log('deb-build', 'core-revision').strip() == REV
assert log('deb-build', 'core-sha256.txt').strip() == DEB
compare = log('deb-build', 'deb-compare.txt')
for needle in ('4 files changed, 183 insertions(+), 304 deletions(-)',
               'File counts: new 659 release 659 ; only in new [] ; only in release []',
               'identical files 610 ; differing files 49 (jar 45 )',
               "install/snapshot_0.xml configurations 15 phantom ['org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport', 'org.eclipse.kura.data.DataService', 'org.eclipse.kura.cloud.CloudService']",
               'install/snapshot_0.xml configurations 12 phantom []',
               'user/snapshots/snapshot_0.xml configurations 12 phantom []',
               'jars whose class entries differ (bytes or set): 2 of 45',       # the same jar appears under plugins/ and libexec/
               "class bytes differ: ['org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker$1.class', 'org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker$Entry.class', 'org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker.class']"):
    assert compare.count(needle) >= 1, needle
assert compare.count("class bytes differ: ['org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker$1.class'") == 2
rows = [line.split('\t') for line in log('fresh-install', 'exit-codes.tsv').splitlines() if line]
assert [label for label, _ in rows] == ['protected-before', 'create', 'stage', 'install', 'identity-anchor', 'installed-main', 'phantom-install-boot',
        'fw-install-boot', 'fw-cold-1', 'phantom-cold-1', 'main-cold-1', 'park', 'protected-after'] and {rc for _, rc in rows} == {'0'}, rows
assert log('fresh-install', 'identity-anchor.log').split('active')[0].strip() == '155:14917746'
summary = {'phantom_tracked': [], 'phantom_listed': [], 'without_definition': [], 'factories': 26, 'registered': 39,
           'phantom_log_lines': [], 'h2_provider': 'STARTING', 'bundles': 244}
for label in ('install-boot', 'cold-1'):
    text = log('fresh-install', 'phantom-%s.log' % label)
    assert 'installed Core: kura-core 6.0.0+api2~git20261207045339.9b62139-1 install ok installed' in text
    assert 'kura/user/snapshots/snapshot_0.xml                             configurations 12  phantom []' in text
    assert 'tracked instances: 22; phantom among them: []; tracked without a definition: []' in text
    assert 'configurable components listed by the product REST: 22; phantom among them: []' in text
    assert 'factories listed: 26' in text and 'Kura log lines naming a phantom pid: []' in text and 'done check' in text
    recorded = json.loads(open(os.path.join(here, 'fresh-install', 'evidence', 'guest', 'phantom-%s.json' % label)).read())
    assert {k: recorded[k] for k in summary} == summary, label
    assert recorded['core'].startswith('kura-core 6.0.0+api2~git20261207045339.9b62139-1 install ok installed')
    assert all(not s['phantom'] for s in recorded['snapshots'])
    factory = [s for s in recorded['snapshots'] if s['path'].endswith('/snapshot_0.xml')]
    assert len(factory) == 1 and factory[0]['configurations'] == 12
    if label == 'cold-1':
        written = [s for s in recorded['snapshots'] if not s['path'].endswith('/snapshot_0.xml')]
        assert len(written) == 1 and written[0]['configurations'] == 23
for label in ('installed-main', 'main-cold-1'):
    text = log('fresh-install', label + '.log')
    for needle in ('Java Main ', 'Recovery HTTPS 200', ':14917746', 'active'):
        assert needle in text, (label, needle)
assert log('fresh-install', 'phantom-install-boot.log').count('first login') == 1 and log('fresh-install', 'phantom-cold-1.log').count('first login') == 0
removed = log('fresh-install', 'container-removed.log')
for needle in ('removed container yofc-phantom-fresh-r373-20261207', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in removed, needle
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R373: the Core deb built from kura 9b62139d88 differs from the release deb by the lazy-bundle fix and the two '
      'factory snapshots only; a fresh install and a cold boot of the release set with it track 22 instances, none of '
      'them a phantom, and list none of the three pids; 6/12')
