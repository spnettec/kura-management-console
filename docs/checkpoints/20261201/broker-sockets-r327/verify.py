#!/usr/bin/env python3
"""R327: release-set Core (a04b2f5) privileged-broker socket permission matrix: a foreign unprivileged uid is refused on
every Kura socket; the Main uid (kurad, one ambient cap) connects only to the brokers meant for Main; the clock broker
cannot pass its own identity check in a Docker container without CAP_SYS_TIME (environment limit, fail-closed)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
m = text('socket-matrix.log'); head, nobody, kurad = m.split('## ')
assert '6.0.0+api2~git20261205025458.a04b2f5-1' in head
def rows(block): return {l.split()[0]: ('absent' if len(l.split()) < 5 else ' '.join(l.split()[4:])) for l in block.splitlines() if l.startswith('/')}
n, k = rows(nobody), rows(kurad)
assert len(n) == 25 and all(v.startswith('REFUSED Permission denied') for p, v in n.items() if v != 'absent'), n
assert sorted(p for p, v in n.items() if v == 'absent') == ['/run/kura-recovery-input.sock', '/run/kura-recovery-main-reader.sock', '/run/kura-recovery-main.sock']
main_brokers = ['/opt/eclipse/kura-filemove-socket/control.sock', '/run/kura-bind-service.sock', '/run/kura-command-executor.sock', '/run/kura-dhcp-service.sock',
                '/run/kura-firewall-publish.sock', '/run/kura-firewall-tables.sock', '/run/kura-icmp-probe.sock', '/run/kura-journal-export.sock',
                '/run/kura-key-service/control.sock', '/run/kura-modem-driver.sock', '/run/kura-modem-reset.sock', '/run/kura-ownership-markers.sock', '/run/kura-reboot-broker/control.sock']
assert sorted(p for p, v in k.items() if v == 'CONNECTED') == sorted(main_brokers), k
for p, v in k.items():
    if p in ('/run/kura-clock-broker/control.sock',): assert v == 'ERROR Connection refused', (p, v)
    elif p not in main_brokers and v != 'absent': assert v.startswith('REFUSED'), (p, v)
assert 'kura active MainPID' in kurad and 'NRestarts 0' in kurad
c = text('clock-broker-caps.log'); assert 'CapBnd:\t0000000000000000' in c and 'CapBnd:\t00000000a82c35fb' in c
assert 'UNSAFE_ACTOR' in text('clock-broker-listen.log') and 'Connection refused' in text('socket-matrix.log')
assert text('park-state.txt').strip() == 'exited 0' and text('lists-after').count('unchanged') == 2
print('R327: release-set broker socket matrix on Core a04b2f5: 22 Kura sockets refuse a foreign uid, the Main uid reaches exactly its 13 broker/control sockets; '
      'the clock broker fail-closes (UNSAFE_ACTOR) in a container whose bounding set lacks CAP_SYS_TIME; 5/12')
