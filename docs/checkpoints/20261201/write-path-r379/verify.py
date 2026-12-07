"""R379, read-only: the Core built from kura 1a23894fa9 on the release set — an update for a pid without a
definition is refused before anything is applied, a defined pid is still updated, and the read-back right after
a PUT of the v4 firewall shows the submitted rules (R337 window closed)."""
import hashlib
import json
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
def log(*parts):
    return open(os.path.join(here, *parts), encoding='utf-8', errors='replace').read()
def result(name):
    return json.loads(re.search(r'^R379 \S+ (\{.*\})$', log('release-set', 'evidence', name + '.log'), re.M).group(1))

build = log('build', 'evidence', 'exit-codes.tsv')
assert [l.split('\t')[1] for l in build.splitlines() if l] == ['0', '0', '0']
assert log('build', 'evidence', 'core-revision').strip() == '1a23894fa9157b809fbe60a3d2e139d47ef68e6d'
assert log('build', 'evidence', 'core-sha256.txt').split()[0] == 'fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535'
module = log('build', 'evidence', 'module-tests-8.log')
assert 'Tests run: 319, Failures: 0, Errors: 0, Skipped: 0' in module
rest = log('build', 'evidence', 'rest-module-tests-5.log')
assert 'Tests run: 16, Failures: 0, Errors: 0, Skipped: 0' in rest
assert 'Tests run: 2, Failures: 0, Errors: 0, Skipped: 0' in log('build', 'evidence', 'lazy-test-alone.log')

undefined = result('verify-undefined')
assert undefined['untracked']['status'] == 404 and 'No configuration definition for pid no.such.pid' in undefined['untracked']['body']
assert undefined['batch'] == {'status': 404, 'h2_before': '900', 'h2_after': '900'}
regression = result('verify-regression')
assert (regression['put'], regression['after'], regression['put_back'], regression['back']) == (200, '1000', 200, '900')
orphan = result('verify-orphan')
assert orphan['status'] == 404 and 'No configuration definition for pid r379-ab' in orphan['body'] and orphan['applied'] is not True
assert orphan['asset'] == {'status': 200, 'applied': True}
back = result('verify-back')
assert back['status'] == 200 and back['applied'] is True
for name in ('verify-window-b', 'verify-window-c'):
    window = result(name)
    assert window['put'] == 200 and window['first_get_has_new_port'] is True and window['first_get_after_seconds'] < 0.2, name
    assert window['write_back'] == 200 and window['port_after_writeback'] is True and window['kernel_after']['5353'] == '1', name
    assert window['kernel_before']['5353'] == '0' and window['restore'] == {'status': 200, 'kernel': {'5353': '0', '67': '0', '8080': '0'}, 'open_ports_restored': True}, name
cold = result('verify-regression-cold')
assert (cold['put'], cold['after'], cold['back']) == (200, '1000', '900') and cold['root'] == 'Root 85:15322467'
rows = [l.split('\t') for l in log('release-set', 'evidence', 'exit-codes.tsv').splitlines() if l]
assert len(rows) == 23 and {rc for _, rc in rows} <= {'0', '1'} and [label for label, rc in rows if rc != '0'] == ['park'], rows
assert 'exited r379-write-path []' in log('release-set', 'evidence', 'park-state-manual.txt')
for label in ('installed-main', 'main-cold-1'):
    text = log('release-set', 'evidence', label + '.log')
    for needle in ('Java Main ', 'Recovery HTTPS 200', ':15322467'):
        assert needle in text, (label, needle)
for needle in ('orbstack VMs: identical', 'parallels VMs: identical'):
    assert needle in log('release-set', 'evidence', 'environment-after.txt')
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R379: on the release set with the Core from 1a23894fa9 an update for a pid without a definition is refused '
      '(404, nothing applied, also for a tracked instance whose package is gone), defined pids update as before, and '
      'the first GET after a PUT already carries the submitted firewall rules; 8/12')
