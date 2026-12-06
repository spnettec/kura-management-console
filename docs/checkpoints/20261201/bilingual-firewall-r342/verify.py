#!/usr/bin/env python3
"""R342: bilingual (EN/ZH) read-back of the firewall open-ports panel through the real GWT console; in the degraded
(empty-snapshot) boot the 9443 recovery endpoint answers but has nothing to recover; an interrupted boot-time firewall
restore leaves a pending record that fails the site firewall on every later boot until it is set aside by hand."""
import os, json
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
def gj(p): return json.load(open(os.path.join(here, 'evidence', p)))
base = text('r342-baseline.log')
assert 'kura=active https=302 activated-y289=5 dhcp=active dns53=24 nat/open=4/1' in base and 'networkDigest=3e931345150081a1 pids=25' in base
c = gj('r342-gwt-create.json'); assert c['zh'] is False and any('5353 udp 192.0.2.0/24 y289lan4' in r for r in c['rowsAfterCreate']) and c.get('error') is None
assert '5353,udp,192.0.2.0/24,y289lan4,,,,#' in text('r342-after-en-create.txt') and '--dport 5353 -j ACCEPT' in text('r342-after-en-create.txt')
z = gj('r342-gwt-read-zh.json'); assert z['zh'] is True and any('5353 udp 192.0.2.0/24 y289lan4' in r for r in z['rowsRead']) and z.get('error') is None
d = gj('r342-gwt-discover-zh.json'); t = '\n'.join(d['texts']['firewall'])
for needle in ('||防火墙|', '||开放端口 IPv4|', '||端口或端口范围|', '||允许的网络|', '||新建|', '||应用|'):
    assert needle in t, needle
i = gj('r342-gwt-invalid-zh-retry1.json'); msg = i['steps'][1]
assert '无效的参数。 指定要为入站连接打开的端口或端口范围（即3040：3050）' in msg and not any('99999' in r for r in i['rowsAfterInvalid'])
e = gj('r342-gwt-invalid.json'); assert 'Invalid parameter. Specify port or range of ports (i.e. 3040:3050) to be opened for inbound connections' in e['steps'][1]
a = text('r342-gwt-read-after.json'); assert '99999' not in a and 'td[]||5353|' in a
cz = gj('r342-gwt-create-zh.json'); assert cz['zh'] is True and any('8080 tcp 192.0.2.0/24 y289lan4' in r for r in cz['rowsAfterCreate'])
assert '8080,tcp,192.0.2.0/24,y289lan4,,,,#' in text('r342-after-zh-create.txt') and '--dport 8080 -j ACCEPT' in text('r342-after-zh-create.txt')
assert any('8080 tcp 192.0.2.0/24 y289lan4' in r for r in gj('r342-gwt-read-retry1.json')['rowsRead'])
# B
em = text('r342-empty-after-reboot.log')
for needle in ('kura=active https=000', 'dhcp=inactive', 'nat/open=0/0', 'recovery https=200', '{"error":"UNAVAILABLE","schema":1}', 'Started kura-key-recovery.service'):
    assert needle in em, needle
# C
assert 'root children=0' in text('r342-empty-write.log')
assert 'root children=26' in text('r342-restore-newest.log')
r = text('r342-restore-after-reboot.log'); assert 'https=302' in r and 'dhcp=inactive' in r and 'nat/open=0/0' in r
f = text('r342-restore-firewall-restart.txt')
assert f.count('Cannot restore site firewall rules: Pending firewall restore belongs to different inputs, Root, boot or namespace') >= 2 and 'failed' in f
inv = text('r342-restore-firewall-investigation.txt')
for needle in ('Failed to apply firewall configuration', 'EOFException: Incomplete firewall publication response'):
    assert needle in inv, needle
st = text('r342-restore-pending-state.txt')
for needle in ('UNKNOWN: unresolved original boot firewall restore', 'Kura firewall publication refused: NO_FIREWALL_RESULT'):
    assert needle in st, needle
pf = text('r342-restore-pending-files.txt'); assert '"bootId": "d6d044a2-99e5-4d56-9adf-8ae9616799ba"' in pf and 'pending.json' in pf
ch = text('r342-restore-chain-journal.txt'); assert 'status=15/TERM' in ch and 'Cannot restore site firewall rules' in ch
sa = text('r342-set-aside-pending.log'); assert 'r342-pending-kept' in sa and 'pending.json' in sa and '.restore-ck3ihq1x' in sa
res = text('r342-resolved-after-reboot.log')
for needle in ('kura=active https=302 activated-y289=5 dhcp=active dns53=24 nat/open=4/1', 'networkDigest=3e931345150081a1 pids=25', 'Result=success ExecMainStatus=0', 'active active'):
    assert needle in res, needle
fin = text('r342-final-state.log'); assert 'kura-management-ui installed' in fin and 'audit-clean' in fin
rows = [l.split('\t') for l in text('r342-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 22 and all(rc == '0' or label in ('install', 'empty-relink', 'set-aside-pending') for label, rc in rows), rows
v = text('r342-vm-inventory.log'); assert 'yofc-gw-15 running' in v and v.split('after')[1].count('yofc-') == 1
print('R342: firewall open-ports panel bilingual create/read/invalid/read-back in EN and ZH through the real console; 9443 answers '
      'UNAVAILABLE in the degraded boot; an interrupted boot-time firewall restore fails the site firewall on every later boot until '
      'the pending record is set aside by hand; 6/12')
