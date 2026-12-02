from pathlib import Path
import re

root = Path(__file__).resolve().parent


def raw(name):
    return (root / name).read_text()


request, pid = raw('request').strip(), raw('pid').strip()
assert re.fullmatch(r'op-[0-9a-f-]{36}', request)
assert re.fullmatch(r'r168-[0-9a-f]{12}', pid)
for phase in ('create', 'cold'):
    log = raw(f'live-{phase}-typed.log')
    assert f'phase={phase} request={request} pid={pid}' in log
    assert 'receipt=CORE_COMMITTED' in log and 'count=1' in log
    assert 'before=ACTIVE' in log and 'consumers=[org.eclipse.kura.core]' in log
    assert 'provider=org.eclipse.kura.cloud.base.provider' in log
    assert f'published=qos1 topic=r168/factory/{phase} countUnchanged=1' in log
    assert raw(f'{phase}.subscriber').strip() == f'r168/factory/{phase} {request}:{phase}'
    delivery = raw('broker-delivery.log')
    assert delivery.count(f'Received PUBACK from r168-observer-{phase}-{pid}') == 1
    assert f'Received PUBLISH from {pid} (d0, q1, r0, m1, \'r168/factory/{phase}\'' in delivery
before, after = raw('main-before.log'), raw('main-after.log')
assert re.findall(r'^(Root .*|.*machine-id|.*snapshot_.*)$', before, re.M) == re.findall(
    r'^(Root .*|.*machine-id|.*snapshot_.*)$', after, re.M)
assert re.search(r'^InvocationID=(.*)$', before, re.M)[1] != re.search(r'^InvocationID=(.*)$', after, re.M)[1]
assert all('NoNewPrivs:\t1' in log and 'Recovery HTTPS 200' in log and 'writers/lease.lock' in log for log in (before, after))
assert raw('installed-payload.tsv').count('PAYLOAD\t') == 273
assert raw('installed-payload.tsv').count('DELAYED\t') == 8
assert len(raw('source-declarations.tsv').splitlines()) == 11
assert 'Boolean cannot be cast to class java.lang.String' in raw('invalid-type-provider.log')
assert 'probe-cold.jar' in raw('cleanup.tsv') and raw('park.log').count('exited 0 []') == 2
for step in ('stage', 'install-corrected', 'installed-payload', 'live-create-typed', 'live-cold-typed', 'continuity', 'park'):
    assert f'{step}\t0\n' in raw('exit-codes.tsv')
print('R168 installed MQTT transport, broker delivery, original receipt and Main restart verified')
