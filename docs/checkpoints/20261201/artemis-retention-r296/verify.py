"""Cold-check R296: kura-artemis 29af8b9 on the current candidate — MQTT over mutual TLS, direct purge, package-absent cold boot, retained reinstall."""
from pathlib import Path
import json
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('exit-codes.tsv').splitlines() if '\t' in l)
for name in ('create', 'deps', 'install', 'installed-main', 'prepare-broker-material', 'seed-broker-rest', 'store-path-repair', 'repair-broker-rest', 'seed-mqtt',
             'installed-payload', 'snapshots-installed', 'purge-direct', 'purged-restart', 'purged-main', 'broker-absent', 'mqtt-absent', 'cold-absent-check', 'cold-absent-main',
             'mqtt-absent-cold', 'reinstall-retained', 'reinstalled-payload', 'reinstalled-restart', 'reinstalled-main', 'broker-restored', 'mqtt-restored', 'final-material', 'park'):
    assert exits[name] == '0', name
assert len(text('stage.log').splitlines()) >= 9  # nine pinned packages streamed and verified inside the guest
pins = text('control/input-pins.tsv'); assert 'a04b2f533af37fc1fbe597c0d5814feb74de0143' in pins and '29af8b9e2c0cfcc2b75ff647c2c7ccfff39c0bca' in pins
install = text('install.log'); assert 'kura-artemis (1.0.0~git20261128175722.29af8b9-1)' in install and 'install-done' in install
payload = lambda n: sorted(l.split()[1:] for l in text(n).splitlines() if l.startswith('PAYLOAD'))
assert len(payload('installed-payload.log')) == 10 and payload('installed-payload.log') == payload('reinstalled-payload.log')
seed = text('seed-mqtt.log'); assert 'Initial publish QoS 1 with RETAIN acknowledged' in seed and 'MQTT rejects wrong application password after mTLS' in seed
restored = text('mqtt-restored.log'); assert 'MQTT retained=1 QoS=1' in restored and 'MQTT rejects wrong application password after mTLS' in restored
assert text('material/seed.mqtt-retained-private.txt') == text('material/restored.mqtt-retained-private.txt')
assert text('material/seed.mqtt-public-leaf.sha256') == text('material/restored.mqtt-public-leaf.sha256')
facts = {p: json.loads(text(f'material/{p}.facts.json')) for p in ('seed', 'repair-path', 'missing', 'restored')}
assert facts['seed']['configMatches'] and facts['restored']['configMatches'] and facts['restored']['configurationReportedByRest']
# seed used the unreadable /etc/kura store path; repair-path moved the same stores to /usr/local/share and the restored configuration equals the repaired one
assert facts['restored']['configSha256'] == facts['repair-path']['configSha256'] != facts['seed']['configSha256']
assert facts['restored']['gwtLeafSha256'] == facts['seed']['gwtLeafSha256'] == facts['repair-path']['gwtLeafSha256']
assert facts['missing']['configMatches'] is False and facts['restored']['snapshot']['sha256'] == facts['missing']['snapshot']['sha256']
assert facts['restored']['boot'] != facts['seed']['boot']
assert 'Artemis provider and loopback MQTT listener are absent' in text('mqtt-absent.log') and 'Artemis provider and loopback MQTT listener are absent' in text('mqtt-absent-cold.log')
assert 'kura-artemis\t' in text('cold-absent-check.log') and 'PID1 started' in text('cold-absent-check.log')
assert 'Main uid 999: repaired stores readable, not writable; original path unreadable' in text('store-path-repair.log')
assert text('snapshots-installed.log').strip() == text('snapshots-reinstalled.log').strip() and len(text('snapshots-installed.log').strip().splitlines()) == 4
assert 'payload identical after reinstall' in text('driver-reinstall.out') if (ev/'driver-reinstall.out').exists() else True
print('R296: kura-artemis 29af8b9 installed with the current candidate served mutual-TLS MQTT, survived direct purge and a package-absent cold boot as absent, '
      'and came back from the retained deb with identical payload, configuration, leaf certificate and retained message')
