"""Cold-check the R273 lost-state-volume re-setup against an initialized database."""
import json
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
setup = text('r273-browser-recovered-setup.json'); assert '"success": true' in setup and '"kind": "operations"' in setup
assert text('r273-before-public-tables.txt') == text('r273-after-public-tables.txt') == '22\n'
blank = json.loads(text('r273-browser-blank-setup-attempt.json'))
assert blank['dispatchedKinds'] == ['pair', 'operations'] and blank['initializeHttp'] == 200
assert json.loads(blank['initializeBody'])['state'] == 'PENDING'
assert any('rejected before database writes' in m for m in blank['visibleRejection']), blank['visibleRejection']
assert blank['readyAfter'] == 503 and blank['statusAfter']['configured'] is False
primary = json.loads(text('r273-browser-recovered-setup.json'))
assert blank['dispatchedIds'][0] != primary['installationId']  # a fresh installation identity on the empty volume
before = json.loads(text('r273-blank-setup-status-before.json')); assert before['configured'] is False and before['installationId'] == blank['dispatchedIds'][0]
assert text('r273-before-ready.json') == text('r273-primary-ready-final.json')
assert 'blank-live=200' in text('r273-blank-health-before.txt') and 'blank-ready=503' in text('r273-blank-health-before.txt')
park = text('r273-park.txt'); assert 'center exited exit=0' in park and 'pg exited exit=0' in park and 'center-blank exited exit=1' in park
assert text('r273-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert text('r273-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
print('R273: empty state volume -> fresh installation identity in setup mode; re-setup against the initialized database '
      'rejected before database writes (configured stays false, ready 503, 22 tables, primary READY body unchanged)')
