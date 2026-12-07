"""R382, read-only: with Agent, Core and Networking installed and authorized, kura-networking purged with plain dpkg
(Kura stopped) leaves the running agent active; after a cold boot without Networking the agent exits with a bare
"No such file or directory (os error 2)" and systemd restarts it. The known R238 gap, seen again in phase 3 of the
matrix; the cause is read from the agent's source (the peer authorization names Core's Networking drop-in)."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
second = os.path.join(here, 'evidence', 'second-run-with-a-cold-boot')
first = os.path.join(here, 'evidence', 'first-run-no-boot')
def log(folder, name):
    return open(os.path.join(folder, name), encoding='utf-8').read()
after_purge = log(second, 'unit-after-purge.log')
assert 'NRestarts=0' in after_purge and 'ActiveState=active' in after_purge and 'SubState=running' in after_purge
after_boot = log(second, 'unit-after-boot-without-networking.log')
for needle in ('ActiveState=activating', 'SubState=auto-restart', 'Error: No such file or directory (os error 2)'):
    assert needle in after_boot, needle
assert 'SubState=auto-restart\nactive\n' in after_boot                  # Kura itself active
assert 'NRestarts=' in after_boot and 'NRestarts=0' not in after_boot
backtrace = log(second, 'backtrace.log')
assert 'Effective non-Root agent profile differs from its reviewed unit' in backtrace      # a drop-in on the unit is refused: no backtrace that way
paths = log(second, 'paths-after-boot.log')
assert 'MISSING AGENT_SOCKET /run/kura-management-agent-runtime/control.sock' in paths and paths.count('present ') >= 2
reinstall = log(second, 'reinstall-networking.log')
assert 'Cannot maintain Networking packages: Original firewall publication is pending' in reinstall     # that boot's root device number had changed (R374)
assert 'Root 95:' in after_boot
assert 'ActiveState=active' in log(first, 'unit-after-purge.log') and 'NRestarts=0' in log(first, 'unit-after-purge.log')
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel
print('R382: purging kura-networking with plain dpkg keeps the running agent up; on the next boot without Networking the '
      'agent exits with a bare ENOENT and is restarted (the known R238 gap); the peer authorization names Core\'s '
      'Networking drop-in; 8/12')
