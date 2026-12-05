"""Cold-check R294: the current candidate passed the four-gateway final verification on four OrbStack guests."""
from pathlib import Path
import json, re
ev = Path(__file__).resolve().parent / 'evidence'; text = lambda n: (ev/n).read_text()
m = json.loads(text('run4/gateway-manifest.json'))
assert m['core']['sha256'].startswith('563cf2f1') and m['core']['revision'].startswith('a04b2f5') and m['agent']['revision'].startswith('017f799')
assert m['console']['image'].startswith('sha256:1263304717f8') and m['console']['revision'].startswith('fd1f9063')
steps = text('run4/steps.tsv')
for needle in (r'OK\twipe', r'OK\tca', r'OK\tconsole', r'OK\tinstall-yofc-gw-[1-4]', r'OK\tenroll-yofc-gw-[1-4]', r'OK\tverify'):
    assert len(re.findall(needle, steps)) >= (4 if 'gw-' in needle else 1), needle
assert '\tFAIL\t' not in steps
assert '4/4 online + kuraAvailable consoleImage=sha256:1263304717f8' in steps
verify = text('run4/verify.txt'); assert verify.count('online=True  kuraAvailable=True') == 4 and 'total=4 online=4 kura_available=4' in verify
result = text('run4/RESULT.md')
for needle in ('12 步，12 步 OK，0 步失败', '4/4 台 online=True 且 kuraAvailable=True', '四台网关的六组件安装回执与本轮摘要一致', '中心运行镜像与源码已核对', '四个独立 CSR、证书、绑定回执和在线身份均已核对'):
    assert needle in result, needle
final = json.loads(text('run4/console-final.json')); assert final['image'] == m['console']['image'] and final['revision'] == m['console']['revision']
csrs = set()
for gw in range(1, 5):
    d = f'gateway-enrollment/yofc-gw-{gw}/'
    csr = text(d+'gateway.csr'); assert 'CERTIFICATE REQUEST' in csr; csrs.add(csr)
    bind = text(d+'bind.txt'); assert 'Identity accepted locally' in bind
    online = json.loads(text(d+'online.json')); assert online.get('online') is True and online.get('kuraAvailable') is True, online
    assert 'Timeout' not in text(d+'browser.log')
assert len(csrs) == 4
scan = json.loads(text('run4/scan.json')); assert scan['errors'] == ['logs/baseline-yofc-gw-4.log:7: E2E-EXIT 1']
route = text('host-route-evidence.log')
for needle in ('gateway: 172.20.1.1', 'gw-1 v4 https 000', 'gw-1 v6 https 000', 'gw-1 local https 302', 'sudo: a password is required'):
    assert needle in route, needle
assert '准备虚拟机' in text('attempts/run5-gw4-install-r285-no-tools-attempt.log')  # hung in prlctl exec: the clone has no Parallels Tools
assert '基线不是干净的' in text('attempts/run5-gw4-install-parallels-dirty-baseline-attempt.log')
assert (ev/'screenshots/gateways-overview.png').stat().st_size > 10000
print('R294: 12/12 steps OK, 4/4 gateways online + kuraAvailable with the current candidate (Core a04b2f5, console fd1f9063) on four OrbStack guests; '
      'the Parallels fourth gateway was replaced because no clean Tools-equipped baseline exists, and enrollment used SSH forwarding around a host route')
