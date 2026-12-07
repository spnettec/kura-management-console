"""R378, read-only: the release center refuses a Hello with another protocol major as PROTOCOL_MISMATCH and admits
the same certificate with the current major."""
import hashlib
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()
probe = log('probe-test.log')
for needle in ('test a_hello_with_another_protocol_major_is_refused_as_protocol_mismatch ... ok', 'test result: ok. 1 passed; 0 failed'):
    assert needle in probe, needle
release = json.load(open(os.path.join(ev, 'console-release.json')))
assert release['image'] == 'sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e' and release['revision'] == 'fd1f9063b59f96f3baedf08ea8475eaa8f3db881'
assert 'sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e running' in log('center-container.txt')
registration = json.load(open(os.path.join(ev, 'gw-registration.json')))
assert registration['registerStatus'] == 201 and registration['receipt'] == {'id': 'yofc-gw-1', 'bindingGeneration': 1, 'certificateSha256': '4ab9d3d6581e77cacaee77b6766986a1858cede7301e0d044f52841eddd5b3c5'}
steps = log('steps.tsv')
assert 'OK\tca\t' in steps and 'OK\tconsole\t' in steps and 'FAIL' not in steps
test = log(os.path.join('..', 'control', 'mtls.rs.with-the-new-test')) if os.path.exists(os.path.join(here, 'control', 'mtls.rs.with-the-new-test')) else open(os.path.join(here, 'control', 'mtls.rs.with-the-new-test')).read()
for needle in ('async fn a_hello_with_another_protocol_major_is_refused_as_protocol_mismatch', 'assert_eq!(error.code(), Code::FailedPrecondition);', 'assert_eq!(error.message(), "PROTOCOL_MISMATCH");', '.expect("the same certificate with the current major is admitted");'):
    assert needle in test, needle
assert log('center-log-tail.txt') == ''
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R378: the release center refused a Hello with protocol major 2 as FailedPrecondition/PROTOCOL_MISMATCH and '
      'admitted the same registered certificate with major 1; nothing logged at the default level; 8/12')
