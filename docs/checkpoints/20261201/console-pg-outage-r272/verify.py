"""Cold-check the R272 center readiness across a PostgreSQL outage."""
from pathlib import Path
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
exits = dict(l.split('\t') for l in text('r272-exit-codes.tsv').splitlines())
assert set(exits.values()) == {'0'} and {'fault-sequence', 'db-down-center-exited', 'center-start-db-up'} < set(exits)
assert text('r272-image-lineage.tsv').splitlines()[1].endswith('fd1f9063b59f96f3baedf08ea8475eaa8f3db881')
setup = text('r272-browser-recovered-setup.json'); assert '"success": true' in setup and '"kind": "pair"' in setup and '"kind": "operations"' in setup
rows = lambda n: [l.split('\t') for l in text(n).strip().splitlines() if l]
outage = rows('r272-outage-samples.tsv'); assert outage[0][2] == '503' and outage[0][3] == '200'
recovered = rows('r272-recovered-samples.tsv'); assert recovered[0][2] == '200' and recovered[0][3] == '200'
assert text('r272-before-center-state.txt') == text('r272-recovered-center-state.txt')
assert 'ready body identical to baseline' in text('r272-recovered-summary.log')
down = rows('r272-db-down-samples.tsv') if (ev / 'r272-db-down-samples.tsv').exists() else []
assert all(r[2] == '503' for r in down)
state = text('r272-db-down-center-state.txt'); assert state.startswith('exited pid=0') and 'exit=1 oom=false' in state and 'restart=no' in state
logs = text('r272-db-down-center-logs.txt'); assert 'Temporary failure in name resolution' in logs and 'error communicating with database' in logs
after = text('r272-recovered-after-restart-summary.log'); assert 'ready=200' in after and 'live=200' in after and 'ready body identical to baseline' in after
assert text('r272-before-public-tables.txt') == text('r272-after-public-tables.txt') == '22\n'
assert text('r272-center-park.txt').startswith('exited exit=0') and text('r272-pg-park.txt').startswith('exited exit=0')
assert text('r272-protected-after.log').splitlines()[0].startswith('55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead running 29706 ')
assert text('r272-only-running-test-vm').split()[:2] == ['yofc-publication-r21-20261201', 'running']
print('R272: running PG outage -> ready 503 with the process alive and recovery without restart; center start with PG down -> fail-fast exit 1; '
      'restart after PG returned -> ready 200 with the baseline body and 22 tables; parked exit 0')
