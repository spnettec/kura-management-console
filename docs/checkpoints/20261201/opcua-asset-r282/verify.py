"""Cold-check R282: OPC UA Asset wire graph created through the formal REST entry; no envelope flow observed."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
assert text('r282-deb-sha256s.txt').split()[0] == '32ff67cb27fdd85f53db3b49d53b95c8f7217817e8e2b83be0dc33694696262c'  # same deb as R279
assert 'opc.tcp://127.0.0.1:17500' in text('r282-peer-ready.txt')
assert '"instanceActive": true' in text('r282-driver-create.log')
state = text('r282-wire-state.log')
for needle in ('"pid":"r282-timer"', '"pid":"r282-asset"', '"pid":"r282-logger"', "'r282-asset', 'r282-logger', 'r282-opcua-driver', 'r282-timer'",
               'envelopes=0 opcua-connect=0 wires=2'):
    assert needle in state, needle
read = text('r282-asset-read.log'); assert 'envelope-lines=0' in read and 'sample-values=0' in read
read7 = text('r282-asset-read-7.log'); assert 'envelope-lines=0' in read7 and 'not attached' in read7  # timer ticks, driver attaches late, still no read
assert 'put -> 200' in text('r282-wire-apply-7.log')  # corrected channel keys accepted
assert 'parked exited 0' in text('r282-park.log')
assert text('r282-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
print('R282: timer ticks and the driver attaches after activation; corrected sample# channel keys accepted; still no read/connect/envelope; not a pass')
print('R282: wire graph (Timer -> OPC UA Asset -> Logger) accepted by PUT /services/wire/v1/graph/snapshot and two wires created; '
      'no WireEnvelope, no OPC UA connection and no sample value observed within the observation window; cause not determined; not a pass')
