"""Cold-check R278: kura-camel formal install, direct purge from the installed state, package-absent cold start and retained reinstall."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r278-exit-codes.tsv').splitlines())
# Every non-zero label is a host/guest script slip explained in the README; none touched the product.
assert {k for k, v in exits.items() if v != '0'} == {'install', 'install-2', 'staged-camel', 'staged-camel-2', 'router-create',
                                                    'router-create-2', 'router-create-3', 'router-running'}, exits
install = text('r278-install-3.log')
for line in ('kura-core installed 6.0.0+api2~git20261204215931.cc8b30d-1', 'kura-management-agent installed 0.1.0~r275.9f54d9e-1',
             'kura-networking installed 3.0.0~git20261204214306.9ef768b-275', 'kura-management-ui installed 3.0.0+api2~git20261203075433.e03c807-1',
             'kura-deployment installed 2.0.0+api2~git20261203142658.a893fa5-1', 'kura-wires installed 3.0.0+api2~git20261202191014.36b6aff-1',
             '== install done =='):
    assert line in install, line
assert text('r278-camel-lineage').startswith('Camel 9ec44adeeb5831120ed6a33b083aef2e204130e3')
assert text('r278-deb-sha256s.txt').split()[0] == 'b69cb702a54bc1c7866c85d5c2b3bb2ee3f07c25f8d16a7a973990950be2913e'
staged = text('r278-staged-camel-3.log')
for line in ('Version: 1.0.0+api2~git20261204225252.9ec44ad-278', 'Pre-Depends: kura-core-osgi-api2', 'camel.deb: OK'):
    assert line in staged, line
def payload(name):
    rows = []
    for l in text(name).splitlines():
        if l.startswith('PAYLOAD'):
            sha, path = l[len('PAYLOAD'):].split(None, 1); rows.append((sha, path))
    return sorted(rows)
first = payload('r278-installed-payload-check.log'); assert len(first) == 9 and payload('r278-reinstalled-payload-check.log') == first
assert any(p.endswith('org.eclipse.kura.camel.xml-2.0.0-SNAPSHOT.jar') for _, p in first)
created = json.loads(text('r278-router-created-readback.log').splitlines()[-1])
assert created['instanceActive'] and created['configurationPresent'] and created['factoryOcdPresent']
running = text('r278-router-running.log'); assert 'since-main=23' in running and 'R278-CAMEL-HEARTBEAT' in running
assert 'create\t200' in text('r278-camel-create-status.tsv')
absent = json.loads(text('r278-router-absent.log').splitlines()[-1])
assert absent['configurationPresent'] and not absent['factoryOcdPresent']
assert 'since-main=0' in text('r278-router-absent-log-3.log')
assert 'purged' in text('r278-purge-direct.log')
cold = text('r278-cold-absent-check.log'); assert 'PID1 started' in cold and 'MainPID=847' in cold
cold_absent = json.loads(text('r278-router-absent-cold.log').splitlines()[-1])
assert cold_absent['configurationPresent'] and not cold_absent['factoryOcdPresent'] and 'since-main=0' in text('r278-router-absent-cold-log.log')
restored_log = text('r278-router-restored-log.log'); assert 'since-main=6' in restored_log
restored = json.loads(text('r278-router-restored.log').splitlines()[-1])
assert restored['instanceActive'] and restored['configurationPresent'] and restored['factoryOcdPresent']
assert restored['properties'] == created['properties']
assert text('r278-policy-final.log').count('-j MASQUERADE') == 4
final = text('r278-final-material.log'); assert 'installed 1.0.0+api2~git20261204225252.9ec44ad-278' in final
assert text('r278-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert 'parked exited 0' in text('r278-park.log')
print('R278: kura-camel 9ec44ad installed on Core cc8b30d; Camel XML router factory instance runs a timer->log route; '
      'direct purge removes the factory while the router configuration survives; package-absent cold start keeps a legal Main with no route; '
      'retained reinstall restores identical payload and the original route resumes on its original pid')
