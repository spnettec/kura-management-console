"""R391, read-only: the four-gateway final verification on the exact release set of the moved tags - Core 1a23894,
Networking 3b40be2, Agent 23508ca, GWT e03c807, Deployment a893fa5, Wires 36b6aff, the console image of the tag - passed
in one run of the installer's entry point: 12 steps OK, 4/4 online with Kura available, no error line in the logs, four
scheme-A enrollments verified. The four earlier attempts failed on the driver (a stale httpd; the enrollment step
navigating once onto the 404 the web console answers before it registers) - read from the outside by an observer."""
import hashlib
import json
import os
import re
import subprocess

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
def log(name):
    return open(os.path.join(ev, name), encoding='utf-8', errors='replace').read()
ws = '/Users/heyoulin/iot-kura-develop/git'
SHA = {'core': 'fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535', 'agent': '8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3',
       'networking': '6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68', 'gwt': '6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176',
       'deployment': '38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9', 'wires': '55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706'}
REV = {'core': '1a23894fa9157b809fbe60a3d2e139d47ef68e6d', 'agent': '23508cac83e678c2b5d32f1b9d6f611d82814b7b', 'networking': '3b40be29216f284e3d10f9bc8361305f4b711a97',
       'gwt': 'e03c80742607d65e2ee4d8eec08873defb81d1e2', 'deployment': 'a893fa5dfcede729a9f3cf5c201dfd17c5eff65a', 'wires': '36b6aff1105f608e6114fef1373f8735905fcb80'}
IMAGE = 'sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e'; CONSOLE_REV = 'fd1f9063b59f96f3baedf08ea8475eaa8f3db881'
m = json.load(open(os.path.join(ev, 'run5', 'gateway-manifest.json'), encoding='utf-8'))
release = json.load(open(os.path.join(ws, 'kura-management-console/docs/releases/v2026.12.0-yofc/manifest.json'), encoding='utf-8'))['components']
for k in SHA:
    assert m[k]['sha256'] == SHA[k] and m[k]['revision'] == REV[k], k
    if k == 'core' and release[k]['revision'] != REV[k]:
        # R399 moved the Core tag on (to 995be9ce0b): this set's Core is on record as that amendment's `previous`
        later = [a for a in json.load(open(os.path.join(ws, 'kura-management-console/docs/releases/v2026.12.0-yofc/manifest.json'), encoding='utf-8'))['amendments'] if a.get('repository') == 'kura' and a['previous']['revision'] == REV[k]]
        assert len(later) == 1 and later[0]['previous']['deb']['sha256'] == SHA[k], later
    else:
        assert release[k]['deb']['sha256'] == SHA[k] and release[k]['revision'] == REV[k], k
assert m['console'] == {'image': IMAGE, 'revision': CONSOLE_REV} and release['console']['image']['id'] == IMAGE and release['console']['revision'] == CONSOLE_REV
steps = log('run5/steps.tsv')
assert '\tFAIL\t' not in steps
ok = re.findall(r'^\d\d:\d\d:\d\d\tOK\t(\S+)', steps, re.M)
assert ok == ['wipe', 'ca', 'console'] + [x for g in range(1, 5) for x in ('install-yofc-gw-%d' % g, 'enroll-yofc-gw-%d' % g)] + ['verify'], ok
for g in range(1, 5):
    line = [l for l in steps.splitlines() if f'\tinstall-yofc-gw-{g}\t' in l][0]
    assert all(sha in line for sha in SHA.values()), g
verify_txt = log('run5/verify.txt')
assert verify_txt.count('online=True  kuraAvailable=True') == 4 and 'total=4 online=4 kura_available=4' in verify_txt
scan = json.load(open(os.path.join(ev, 'run5', 'scan.json'), encoding='utf-8'))
assert scan['errors'] == [] and scan['warningKinds'] == {'update-rc.d: warning: start and stop actions are no longer supported; falling back to defaults': 16,
                                                         'dpkg-statoverride: warning: --update given but /var/log/chrony does not exist': 4}, scan['warningKinds']
assert len(scan['warnings']) == 40 and 'ALL STEPS PASSED' in log('run5/transcript.log').splitlines()
final = json.load(open(os.path.join(ev, 'run5', 'console-final.json'), encoding='utf-8'))
assert final['image'] == IMAGE and final['revision'] == CONSOLE_REV
result = log('run5/RESULT.md')
for needle in ('12 步，12 步 OK，0 步失败', 'transcript 末尾 有 `ALL STEPS PASSED`', '4/4 台 online=True 且 kuraAvailable=True', '0 行命中错误类模式',
               '四份网关下载回执与安装配对一致', '四台网关的六组件安装回执与本轮摘要一致', '四个独立 CSR、证书、绑定回执和在线身份均已核对'):
    assert needle in result, needle
CSR = {1: '77642e79-a912-48db-aa87-e95be7bd1b39', 2: '003f1b75-a7d9-486b-a037-187bf2bf8389', 3: 'f228d336-e92c-470a-924a-d164b5b14a10', 4: '9abed98b-9c6b-4de0-b6d7-4aa0a6274f30'}
for g, csr in CSR.items():
    d = os.path.join(ev, 'gateway-enrollment', 'yofc-gw-%d' % g)
    names = set(os.listdir(d))
    assert {'gateway.csr', 'leaf.pem', 'request-id', 'bind.txt', 'online.json', 'registration.json', 'staged-manifest.json', 'gwt-bound.png', 'gwt-connected.png'} <= names, (g, names)
    assert 'gwt-admin-password' not in names
    assert f'\tenroll-yofc-gw-{g}\tKura CSR {csr} · Identity accepted locally' in steps, g
    assert 'BEGIN CERTIFICATE REQUEST' in open(os.path.join(d, 'gateway.csr')).read()
    assert 'Identity accepted locally' in open(os.path.join(d, 'bind.txt')).read()
    assert json.load(open(os.path.join(d, 'online.json'))) and json.load(open(os.path.join(d, 'registration.json')))
assert {'01-console-setup-wizard.png', '02-console-login.png', 'gateways-overview.png'} == set(os.listdir(os.path.join(ev, 'screenshots')))
for name in ('01-console-setup-wizard.png', '02-console-login.png', 'gateways-overview.png'):
    assert open(os.path.join(ev, 'screenshots', name), 'rb').read(8) == b'\x89PNG\r\n\x1a\n'
# the attempts and the observer that read the cause from the outside
assert '\tFAIL\tenroll-yofc-gw-1\t' in log('attempts/run1/steps.tsv') and '\tOK\tinstall-yofc-gw-1\t' in log('attempts/run1/steps.tsv')
assert "waiting for locator('#login-user')" in log('attempts/run1/gw-1-browser.log')
assert log('attempts/run2/steps.tsv').count('\tOK\t') == 3 and 'install-yofc-gw-1' not in log('attempts/run2/steps.tsv')
assert 'FAILED at: 04-gateway-install' in log('run-logs/run2.log')
assert '\tFAIL\tenroll-yofc-gw-1\t' in log('attempts/run3/steps.tsv')
assert '\tFAIL\tenroll-yofc-gw-1\t' in log('attempts/run4/steps.tsv')
server = log('attempts/observer-run4/server.log')
rows = [l for l in server.splitlines() if ' auth[' in l]
assert rows[0].split(' auth[')[1].startswith('404') and all(' auth[200 ' in l for l in rows[1:5]), rows[:5]
browser = log('attempts/observer-run4/browser.log')
assert 'status 404 https://127.0.0.1:18460/admin/auth' in browser and 'Error 404 Not Found' in browser and 'login-user visible: false' in browser
browser5 = log('attempts/observer-run5/browser.log')
assert 'login-user visible: true' in browser5
# the committed harness carries the status wait; the wrong body-based wait is gone
harness = subprocess.run(['git', '-C', os.path.join(ws, 'kura-management-console'), 'show', 'HEAD:docs/e2e-scripts-20261126/05-gateway-enroll.sh'], capture_output=True, text=True, check=True).stdout
assert "--write-out '%{http_code}'" in harness and 'https://$base/admin/auth' in harness and "grep -q 'login-user'" not in harness
# scene: R21 untouched, the containers as before, the round's VMs and compose resources gone
assert log('scene/r21-root-before') == log('scene/r21-root-after') and 'Root 96:257' in log('scene/r21-root-before')
assert log('scene/before-docker') == log('scene/after-docker')
after = log('scene/after-teardown')
assert after.startswith('orbstack machines:\nyofc-publication-r21-20261201') and 'r391 containers: 0' in after and 'r391 volumes: 0' in after and 'r391 networks: 0' in after and 'listeners on 18443/18444/18999: 0' in after
assert len(log('scene/after-run-orb').splitlines()) == 5          # R21 and the four gateways while the round ran
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R391: the four-gateway final verification on the exact release set passed in one run - 12 steps OK, 4/4 online with '
      'Kura available, no error line, four scheme-A enrollments verified; the four earlier attempts failed on the driver '
      '(stale httpd; the enrollment step navigating once onto the 404 the web console answers before it registers); 8/12')
