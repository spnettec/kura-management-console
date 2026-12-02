#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-cold-r119-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test ! -e /etc/kura/firewall-owner-agent
test -f /var/lib/kura-legacy-firewall/rules/iptables
test -f /var/lib/kura-legacy-firewall/rules/ip6tables
cd /srv/yofc-r119
python3 -B - <<'PY'
from collections import Counter
import json, shlex, subprocess
from pathlib import Path

headers = {
    'dst': 'ipv6-opts', 'hop': 'hop-by-hop', 'route': 'ipv6-route',
    'frag': 'ipv6-frag', 'auth': 'ah', 'none': 'ipv6-nonxt',
}
tcp_order = 'FIN,SYN,RST,PSH,ACK,URG'.split(',')

def canonical(row):
    words = shlex.split(row)
    if words[3:9] == ['tcp', '!', '--syn', '-m', 'conntrack', '--ctstate']:
        assert words[9] == 'NEW'
        words[4:10] = ['-m', 'conntrack', '--ctstate', 'NEW', '-m', 'tcp', '!', '--tcp-flags', 'FIN,SYN,RST,ACK', 'SYN']
    if '--tcp-flags' in words:
        idx = words.index('--tcp-flags')
        if ('tcp', '-m', 'tcp') != tuple(words[3:6]) and words[idx-1] != '!':
            words[idx:idx] = ['-m', 'tcp']
            idx += 2
        for i in (idx + 1, idx + 2):
            if words[i] == 'ALL':
                words[i] = ','.join(tcp_order)
            elif words[i] != 'NONE':
                chosen = words[i].split(',')
                assert len(set(chosen)) == len(chosen) and set(chosen) <= set(tcp_order)
                words[i] = ','.join(flag for flag in tcp_order if flag in chosen)
    if '-m' in words and 'ipv6-icmp' in words:
        idx = words.index('-m')
        if words[idx+1] == 'ipv6-icmp':
            words[idx+1] = 'icmp6'
    if '--header' in words:
        idx = words.index('--header') + 1
        words[idx] = headers.get(words[idx], words[idx])
    return tuple(words)

expected = json.loads(Path('flood-baseline.json').read_text())
for cli, rows in expected.items():
    previous = subprocess.check_output([cli + '-save', '-t', 'mangle'], text=True).splitlines()
    active = [line for line in previous if line.startswith('-A ') and line.endswith(' -j DROP')]
    planned = Counter(map(canonical, rows))
    observed = Counter(map(canonical, active))
    assert observed == planned, (cli, observed - planned, planned - observed)
    for key in observed:
        _, *rule = key
        subprocess.run([cli, '-w', '-t', 'mangle', '-C', *rule], check=True)
    print(cli, len(rows), dict(Counter(shlex.split(row)[1] for row in active)),
          'every packaged predicate matches a live rule')
PY
