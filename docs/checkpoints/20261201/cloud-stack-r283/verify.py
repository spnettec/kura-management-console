"""Cold-check R283: Raw MQTT three-member stack created, configured and connected through the product cloudconnection REST entry."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('r283-deb-sha256s.txt').split()[0] == 'fae9ac04777622fbdcd98e26bb8653fb46c4c1cb3c2ce905c960784df158d2c8'  # same deb as R280
create = text('r283-product-create.log')
for needle in ('create\t200', 'stack-pids\t200', 'MqttDataTransport-', 'DataService-', 'endpoint=r283-raw2'):
    assert needle in create, needle
cfg = text('r283-product-configure-2.log'); assert 'configure\t200' in cfg and 'connect\t200' in cfg
assert '{"connected":true}' in text('r283-product-connected-2.log') or '{"connected":true}' in text('r283-product-connected-settled.log')
inst = text('r283-product-connected-settled.log') + text('r283-manual-stack-delete.log')
assert "('r283-raw2', 'CONNECTED')" in inst
broker = text('r283-broker-settled.log') + text('r283-broker-final-2.log')
assert 'New client connected from 127.0.0.1' in broker and 'as r283-raw-fixture' in broker and 'k31' in broker
purged = text('r283-product-purged.log'); assert '{"connected":true}' in purged
cold = text('r283-product-cold.log'); assert 'connected\t404' in cold
assert 'installed 3.0.0+api2~git20261204232134.6344527-280' in text('r283-cold-evidence.log')
assert '"state": "CONNECTED"' in text('r283-product-reconnect.log') and 'New client connected' in text('r283-broker-final-2.log')
assert 'identical' in text('r283-payload-identical.txt') and 'purged' in text('r283-purge-direct.log')
assert text('r283-policy-final.log').count('-j MASQUERADE') == 4
assert 'parked exited 0' in text('r283-park.log')
assert text('r283-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R283: Raw MQTT stack created/configured/connected over the product cloudconnection REST; independent Mosquitto sees client r283-raw-fixture with keep-alive 31; '
      'the connection survives a direct purge of kura-cloud (held by the Core DataService); package-absent cold start loses the endpoint (isConnected 404); '
      'retained reinstall restores identical payload and the endpoint reconnects')
