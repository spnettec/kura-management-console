#!/usr/bin/env python3
"""R348: on the release-tag Core without the Agent, the WatchdogService (a real caller inside Main) asks the typed reboot
broker to reboot the host after its grace period; the broker accepts, the guest really reboots (new boot id), the ACCEPTED
receipt survives, the watchdog is not re-armed from a snapshot and the configuration is switched off through the REST."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(p): return open(os.path.join(here, 'evidence', p), encoding='utf-8', errors='replace').read()
def has(p, *needles):
    t = text(p)
    for n in needles: assert n in t, (p, n)
b = text('r348-baseline.log')
for n in ('kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1', 'kura-networking installed 3.0.0~git20261205102111.729c661-297',
          "no packages found matching kura-management-agent", 'audit rows: 0'):
    assert n in text('r348-standalone-install.log'), n
for n in ('boot=1fca8aec-43b0-45c9-b165-88e3c2582d4a', "ls: cannot access '/dev/watchdog'", 'ActiveState=active SubState=listening  ActiveState=inactive SubState=dead',
          'operations', '-rw------- root:root 0 /var/lib/kura-reboot-broker/admission.lock', 'Main pid=12091 CapEff=0000000000000400 CapBnd=0000000000000400 NoNewPrivs=1',
          'get-before\t200'):
    assert n in b, n
assert 'intent.json' not in b and 'result.json' not in b
a = text('r348-arm.log')
for n in ("'failOnUnavailableDevice': ['false']", "'enabled': ['false']", 'put-watchdog\t200', 'get-watchdog\t200', 'armed-at 2026-12-06T15:18:25Z'):
    assert n in a, n
p = text('r348-previous-boot.log')
for n in ("Checking for device recovery for 300000 ms", '23:23:25,915', 'Watchdog device is still unavailable after the grace period. Requesting reboot',
          'Writing reboot cause file...done', '1fca8aec43b045c9b16588e3c2582d4a Sun 2026-12-06 23:13:22 CST Sun 2026-12-06 23:23:37 CST',
          '02fb9bca79c44d8d85f5d8105c83aaf5 Sun 2026-12-06 23:23:37 CST Sun 2026-12-06 23:39:34 CST',
          'ffb7e54585d04e3da835bf5aeca1090d Sun 2026-12-06 23:39:37 CST', 'guard: copied snapshot_1796570292529.xml -> snapshot_1796571577672.xml',
          "Watchdog device '/dev/watchdog' does not exist$"):
    assert n in p, n
r = text('r348-product-reboot.log')
for n in ('23:23:26.015731', 'Started kura-reboot-broker.service - YOFC Kura typed host reboot actor.',
          'The system will reboot now!', 'System is rebooting.', 'Stopping kura-reboot-broker.service',
          '23:23:37.749865', 'guard: copied snapshot_1796570292529.xml -> snapshot_1796570617748.xml',
          '23:23:38.853494', 'Started kura.service - Kura.', '23:39:34.211427', 'Stopped kura.service - Kura.',
          '23:23:42,121', 'Loading init configurations from: 1796570617748', '23:39:41,970', 'Loading init configurations from: 1796571577672',
          'reboot requests in the whole log: 1',
          "snapshot_1796570292529.xml {'failOnUnavailableDevice': ['false'], 'enabled': ['false']}",
          "snapshot_1796570617748.xml {'failOnUnavailableDevice': ['false'], 'enabled': ['false']}"):
    assert n in r, n
d = text('r348-disarm.log')
for n in ('put-disarm\t200', 'get-disarm\t200', "after disarm: {'enabled': False, 'failOnUnavailableDevice': False}", 'snapshot _write 200',
          'boot=ffb7e545-85d0-4e3d-a835-bf5aeca1090d kura=active', '"action":"reboot","bootId":"1fca8aec-43b0-45c9-b165-88e3c2582d4a"',
          '"reason":"MANAGER_ACCEPTED"', '"state":"ACCEPTED"', 'reboot cause file: 1796570605922', "Watchdog device '/dev/watchdog' does not exist"):
    assert n in d, n
f = text('r348-final-state.log')
assert 'kura-core installed 6.0.0+api2~git20261205025458.a04b2f5-1' in f and 'no packages found matching kura-management-agent' in f and 'audit rows: 0' in f
assert text('r348-boot-before.txt').strip() == '1fca8aec-43b0-45c9-b165-88e3c2582d4a'
assert ' 0 ffb7e54585d04e3da835bf5aeca1090d Sun 2026-12-06 23:39:37 CST' in r   # the third boot, after the manual stop/start
o = text('r348-orbstack-host-timeline.txt')
for n in ('15:23:35', 'agent stopped unexpectedly, stopping container', 'failed to stop container', '15:24:07'):
    assert n in o, n
rows = [l.split('\t') for l in text('r348-exit-codes.tsv').splitlines() if l.strip()]
assert len(rows) == 11 and [l for l, rc in rows if rc != '0'] == ['after-reboot'], rows
for l in ('create', 'deps', 'stage', 'standalone-install', 'baseline', 'arm', 'disarm', 'previous-boot', 'product-reboot', 'final-state'):
    assert [l, '0'] in rows, l
inv = text('r348-vm-inventory.log'); before, after = inv.split('after-delete')
assert '"name": "yofc-gw-20"' in before and 'yofc-gw-20' not in after and 'yofc-publication-r21-20261201' in after
print('R348: reboot broker positive proof on the release-tag Core without the Agent: WatchdogService -> typed broker -> '
      'systemctl reboot accepted -> real reboot (new boot id) -> ACCEPTED receipt kept; no reboot loop; watchdog switched off '
      'through the REST; 6/12')
