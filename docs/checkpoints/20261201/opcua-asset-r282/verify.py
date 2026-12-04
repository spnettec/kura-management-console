"""Cold-check R282: OPC UA Asset reads over a REST-built wire graph; direct purge, package-absent cold start and retained reinstall."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('r282-deb-sha256s.txt').split()[0] == '32ff67cb27fdd85f53db3b49d53b95c8f7217817e8e2b83be0dc33694696262c'  # same deb as R279
assert 'opc.tcp://127.0.0.1:17500' in text('r282-peer-ready.txt') and '"instanceActive": true' in text('r282-driver-create.log')
assert 'put -> 200' in text('r282-wire-apply-7.log') and 'wires=2' in text('r282-wire-state.log')
ok = text('r282-asset-read-success.log')
for needle in ('"name":"sample","type":"READ","valueType":"INTEGER"', '"channelFlag":"SUCCESS"', '"value":17511', 'Received WireEnvelope', 'sample : 17511'):
    assert needle in ok, needle
assert '"channelFlag":"FAILURE"' in text('r282-asset-channels-fixed.log')  # node.id must be the bare identifier
purged = text('r282-asset-purged-2.log'); assert '"name":"sample"' in purged and 'http=500' in purged and 'envelopes=0' in purged and 'driver-not-attached=16' in purged
cold = text('r282-asset-cold-absent.log'); assert '"name":"sample"' in cold and 'http=500' in cold and 'envelopes=0' in cold
assert 'purged' in text('r282-purge-direct.log')
restored = text('r282-asset-restored-2.log'); assert '"channelFlag":"SUCCESS"' in restored and '"value":17511' in restored and 'sample-values=7' in restored
assert 'identical' in text('r282-payload-identical.txt')
assert 'da10ce94e920f3a3d380686b148be12135f2ebcf6b8abae19e946115e9e4768c' in text('r282-log4j-restored.txt')
assert 'parked exited 0' in text('r282-park-2.log')
assert text('r282-protected-after-3.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R282: Timer -> OPC UA Asset -> Logger graph built over REST; the Asset reads 17511 from the independent loopback peer every 2 s; '
      'direct purge keeps the channel configuration but reads fail; package-absent cold start keeps a legal Main with failing reads; '
      'retained reinstall restores the identical payload and the original asset resumes reading 17511')
