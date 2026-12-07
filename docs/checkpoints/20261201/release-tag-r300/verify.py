#!/usr/bin/env python3
"""R300 / v2026.12.0-yofc 冷读复核。

只依赖本检查点提交树内的 evidence；工作区各子仓库存在时再核对标签指向，
发行包原件存在时再重算 SHA-256（原件不入库，缺失只提示不判失败）。
"""
import hashlib
import json
import os
import re
import subprocess

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')


def text(p):
    return open(os.path.join(ev, p), encoding='utf-8').read()


def jsonf(p):
    return json.loads(text(p))


TAG = 'v2026.12.0-yofc'
expected = {
    'core': ('kura', 'a04b2f533af37fc1fbe597c0d5814feb74de0143', '563cf2f1'),
    'agent': ('kura-management-agent', '017f79922f0fc1244cb0e2ec28c969514d696f4f', '8810f872'),
    'networking': ('kura-networking', '729c66146d911cda1d5c35573c3cdc13fa49c740', 'ba1e18b5'),
    'gwt': ('kura-management-ui', 'e03c80742607d65e2ee4d8eec08873defb81d1e2', '6ee7203d'),
    'deployment': ('kura-deployment', 'a893fa5dfcede729a9f3cf5c201dfd17c5eff65a', '38a8dc7f'),
    'wires': ('kura-wires', '36b6aff1105f608e6114fef1373f8735905fcb80', '55bf27dd'),
}
console_rev = 'fd1f9063b59f96f3baedf08ea8475eaa8f3db881'
console_image = 'sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e'

# 发行清单与四机安装摘要
m = jsonf('run2/gateway-manifest.json')
for k, (repo, rev, sha) in expected.items():
    assert m[k]['revision'] == rev and m[k]['sha256'].startswith(sha), k
assert m['console']['image'] == console_image and m['console']['revision'] == console_rev
steps = text('run2/steps.tsv')
assert '\tFAIL\t' not in steps
ok = re.findall(r'^\d\d:\d\d:\d\d\tOK\t(\S+)', steps, re.M)
assert ok == ['wipe', 'ca', 'console', 'install-yofc-gw-1', 'enroll-yofc-gw-1', 'install-yofc-gw-2',
              'enroll-yofc-gw-2', 'install-yofc-gw-3', 'enroll-yofc-gw-3', 'install-yofc-gw-4',
              'enroll-yofc-gw-4', 'verify'], ok
for g in range(1, 5):
    line = [l for l in steps.splitlines() if f'\tinstall-yofc-gw-{g}\t' in l][0]
    for _, _, sha in expected.values():
        assert sha in line, (g, sha)
verify = text('run2/verify.txt')
assert verify.count('online=True  kuraAvailable=True') == 4 and 'total=4 online=4 kura_available=4' in verify
scan = jsonf('run2/scan.json')
assert scan['errors'] == [] and len(scan['warnings']) == 20, scan
final = jsonf('run2/console-final.json')
assert final['image'] == console_image and final['revision'] == console_rev
result = text('run2/RESULT.md')
for needle in ('12 步，12 步 OK，0 步失败', '4/4 台 online=True 且 kuraAvailable=True', '0 行命中错误类模式',
               '四台网关的六组件安装回执与本轮摘要一致', '中心运行镜像与源码已核对',
               '四个独立 CSR、证书、绑定回执和在线身份均已核对'):
    assert needle in result, needle
csrs = set()
for g in range(1, 5):
    d = f'gateway-enrollment/yofc-gw-{g}/'
    csr = text(d + 'gateway.csr')
    assert 'CERTIFICATE REQUEST' in csr and 'PRIVATE KEY' not in csr
    csrs.add(csr)
    assert 'Identity accepted locally' in text(d + 'bind.txt')
    online = jsonf(d + 'online.json')
    assert online.get('online') is True and online.get('kuraAvailable') is True, online
    reg = jsonf(d + 'registration.json')
    assert reg['registerStatus'] == 201 and reg['onlineBeforeBind'] is False, reg
    enr = jsonf(d + 'enrollment.json')
    assert enr['certificateSha256'] == reg['receipt']['certificateSha256'] and enr['gateway'] == reg['receipt']['id']
    assert enr['requestId'] in text(d + 'staged-manifest.json')
    assert not os.path.exists(os.path.join(ev, d, 'gwt-admin-password'))
assert len(csrs) == 4
assert (ev + '/screenshots/gateways-overview.png') and os.path.getsize(ev + '/screenshots/gateways-overview.png') > 10000

# 标签回读与镜像输入核对
tags = text('tags-readback.txt')
for repo, rev, _ in expected.values():
    sec = tags.split(f'## {repo} ')[1].split('\n## ')[0]
    assert f'local peeled:     {rev}' in sec and f'{rev}\trefs/tags/{TAG}^{{}}' in sec, repo
sec = tags.split('## kura-management-console ')[1].split('\n## ')[0]
assert f'local peeled:     {console_rev}' in sec and f'{console_rev}\trefs/tags/{TAG}^{{}}' in sec
deb = text('deb-sha256.txt')
assert deb.count('match True') == 6 and 'match False' not in deb
assert 'changed image inputs fd1f9063..HEAD: 0 files' in text('console-image-inputs-check.txt')

# 可选：工作区仓库与发行包原件
ws = os.path.abspath(os.path.join(ev, *(['..'] * 6)))
# 标签后来按用户决定移动过（R375、R385、R388）。每一次移动都记在发行 manifest 的 amendments 里：一条 amendment 的
# `previous` 是移动前的提交，移到的那次是下一条 amendment 的 `previous`，最后一条是组件块。有工作区时按这条链核对，
# 不要求标签仍停在 R300 的提交上。
manifest_now = os.path.join(ws, 'kura-management-console', 'docs', 'releases', 'v2026.12.0-yofc', 'manifest.json')
current_manifest = json.load(open(manifest_now, encoding='utf-8')) if os.path.exists(manifest_now) else None
def tag_chain(repo, component, rev):
    moves = [a for a in current_manifest['amendments'] if a.get('repository') == repo]
    chain = [rev]
    while True:
        step = [i for i, a in enumerate(moves) if a['previous']['revision'] == chain[-1]]
        if not step:
            return chain
        i = step[0]
        chain.append(moves[i + 1]['previous']['revision'] if i + 1 < len(moves) else current_manifest['components'][component]['revision'])
live = []
for component, (repo, rev, _) in list(expected.items()) + [('console', ('kura-management-console', console_rev, ''))]:
    if not os.path.isdir(os.path.join(ws, repo, '.git')):
        continue
    got = subprocess.check_output(['git', '-C', os.path.join(ws, repo), 'rev-parse', f'{TAG}^{{commit}}']).decode().strip()
    if got != rev:
        chain = tag_chain(repo, component, rev)
        assert chain[-1] == got and len(set(chain)) == len(chain), (repo, got, rev, chain)
    live.append(repo)
recomputed = []
for k, (_, _, _) in expected.items():
    src = m[k]['deb']
    if os.path.isabs(src) and os.path.exists(src):
        h = hashlib.sha256(open(src, 'rb').read()).hexdigest()
        assert h == m[k]['sha256'], k
        recomputed.append(k)


print(f'R300/{TAG}: 12/12 steps OK, 4/4 gateways online + kuraAvailable, 0 error log lines; '
      f'6 deb SHA-256 recorded and recomputed for {recomputed}; 7 annotated tags verified live in {live}')
