"""Cold-check R280: kura-cloud formal install with its component factories, direct purge, package-absent cold start and retained reinstall."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r280-exit-codes.tsv').splitlines())
assert exits and all(v == '0' for v in exits.values()), exits
install = text('r280-install.log')
for line in ('kura-core installed 6.0.0+api2~git20261204215931.cc8b30d-1', 'kura-management-agent installed 0.1.0~r275.9f54d9e-1',
             'kura-networking installed 3.0.0~git20261204214306.9ef768b-275', '== install done =='):
    assert line in install, line
assert text('r280-cloud-lineage').startswith('Cloud 6344527e27b5baaf239693e208b9fc01029365b0')
assert text('r280-deb-sha256s.txt').split()[0] == 'fae9ac04777622fbdcd98e26bb8653fb46c4c1cb3c2ce905c960784df158d2c8'
staged = text('r280-staged-cloud.log')
for line in ('Version: 3.0.0+api2~git20261204232134.6344527-280', 'Pre-Depends', 'cloud.deb: OK'):
    assert line in staged, line
def payload(name):
    return sorted(tuple(l[len('PAYLOAD'):].split(None, 1)) for l in text(name).splitlines() if l.startswith('PAYLOAD'))
first = payload('r280-installed-payload-check.log'); assert len(first) == 12 and payload('r280-reinstalled-payload-check.log') == first
keys = ('cloudcat', 'cloudservice', 'raw', 'rawPublisher', 'rawSubscriber', 'sparkplug', 'sparkplugDevice')
inst = json.loads(text('r280-factories-installed.log').splitlines()[-1]); assert all(inst['factories'][k] for k in keys) and inst['totalFactoryOcds'] == 41
absent = json.loads(text('r280-factories-absent.log').splitlines()[-1]); assert not any(absent['factories'].values()) and absent['totalFactoryOcds'] == 24
cold = json.loads(text('r280-factories-absent-cold.log').splitlines()[-1]); assert not any(cold['factories'].values()) and cold['totalFactoryOcds'] == 23
assert 'PID1 started' in text('r280-cold-absent-check.log') and 'MainPID=839' in text('r280-cold-absent-check.log')
restored = json.loads(text('r280-factories-restored.log').splitlines()[-1]); assert all(restored['factories'][k] for k in keys) and restored['totalFactoryOcds'] == 41
assert 'purged' in text('r280-purge-direct.log')
assert text('r280-policy-final.log').count('-j MASQUERADE') == 4
assert 'installed 3.0.0+api2~git20261204232134.6344527-280' in text('r280-final-material.log')
assert text('r280-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert 'parked exited 0' in text('r280-park.log')
print('R280: kura-cloud 6344527 installed on Core cc8b30d contributes all seven Cloud component factories; direct purge removes them; '
      'package-absent cold start keeps a legal Main without them; retained reinstall restores identical payload and the factories; '
      'no CloudService stack was created, so no broker connection is claimed')
