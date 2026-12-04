"""Cold-check R279: kura-opcua formal install, Driver factory instance, direct purge, package-absent cold start and retained reinstall."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r279-exit-codes.tsv').splitlines())
assert exits and all(v == '0' for v in exits.values()), exits
install = text('r279-install.log')
for line in ('kura-core installed 6.0.0+api2~git20261204215931.cc8b30d-1', 'kura-management-agent installed 0.1.0~r275.9f54d9e-1',
             'kura-networking installed 3.0.0~git20261204214306.9ef768b-275', '== install done =='):
    assert line in install, line
assert text('r279-opcua-lineage').startswith('OPC UA 31c6363c7550fa7b2e61bba642b7d24192714f92')
assert text('r279-deb-sha256s.txt').split()[0] == '32ff67cb27fdd85f53db3b49d53b95c8f7217817e8e2b83be0dc33694696262c'
staged = text('r279-staged-opcua.log')
for line in ('Version: 2.0.0+api2~git20261204231521.31c6363-279', 'Pre-Depends: kura-core-osgi-api2', 'opcua.deb: OK'):
    assert line in staged, line
def payload(name):
    return sorted(tuple(l[len('PAYLOAD'):].split(None, 1)) for l in text(name).splitlines() if l.startswith('PAYLOAD'))
first = payload('r279-installed-payload-check.log'); assert len(first) == 9 and payload('r279-reinstalled-payload-check.log') == first
assert any(p.endswith('org.eclipse.kura.driver.opcua.provider-2.0.0-SNAPSHOT.jar') for _, p in first)
assert 'opc.tcp://127.0.0.1:17500' in text('r279-peer-ready.txt') and json.loads(text('r279-peer-read.log').splitlines()[-1]) == {'readOnly': 17512, 'sample': 17511}
assert 'create\t200' in text('r279-opcua-create-status.tsv')
created = json.loads(text('r279-driver-create.log').splitlines()[-1]); assert created['instanceActive'] and created['factoryOcdPresent']
absent = json.loads(text('r279-driver-absent.log').splitlines()[-1]); assert absent['instanceActive'] and not absent['factoryOcdPresent']
assert 'purged' in text('r279-purge-direct.log')
assert 'PID1 started' in text('r279-cold-absent-check.log') and 'MainPID=837' in text('r279-cold-absent-check.log')
cold = json.loads(text('r279-driver-absent-cold.log').splitlines()[-1]); assert cold['instanceActive'] and not cold['factoryOcdPresent']
restored = json.loads(text('r279-driver-restored.log').splitlines()[-1]); assert restored['instanceActive'] and restored['factoryOcdPresent']
for name in ('r279-driver-connected.log', 'r279-driver-restored-log.log'):
    assert 'connected-since-main=0' in text(name)  # the Driver connects lazily; no Asset read was driven in this round
assert text('r279-policy-final.log').count('-j MASQUERADE') == 4
assert 'installed 2.0.0+api2~git20261204231521.31c6363-279' in text('r279-final-material.log')
assert text('r279-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert 'parked exited 0' in text('r279-park.log')
print('R279: kura-opcua 31c6363 installed on Core cc8b30d; OPC UA Driver factory instance registered against an independent loopback endpoint; '
      'direct purge removes the factory while the driver configuration survives; package-absent cold start keeps a legal Main; '
      'retained reinstall restores identical payload and the factory; no Asset read was driven, so no connection is claimed')
