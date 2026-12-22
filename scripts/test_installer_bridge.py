"""Exercise the online installer's upgrade policy with an isolated systemd model."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


INSTALLER = Path(__file__).resolve().parents[1] / 'crates/console/src/installer.sh'
UNITS = ('yofc-agent-bridge.path', 'yofc-agent-bridge.timer', 'yofc-agent-bridge-observer.service')

# Run the actual installer functions without invoking main, dpkg or the host manager.
HARNESS = r"""
tmp=$PWD
config=$PWD/etc
admin=$PWD/admin
bridge_plan=$config/bridge-upgrade-test
version() {
    test "$1" = kura-management-agent-bridge || exit 2
    if [ -e addon ]; then echo 'installed 1'; fi
}
systemctl() {
    echo "$*" >>actions
    case "$1" in
        show)
            case "$3" in
                LoadState) if test -f "$5.policy"; then echo loaded; else echo not-found; fi ;;
                UnitFileState) cat "$5.policy" ;;
                ActiveState) cat "$5.state" ;;
                *) exit 2 ;;
            esac ;;
        enable|disable|mask)
            test ! -e fail || return 1
            case "$1" in
                enable) policy=enabled ;;
                disable) policy=disabled ;;
                mask) policy=masked ;;
            esac
            if [ "$2" = --runtime ]; then
                echo "$policy-runtime" >"$3.policy"
            else
                echo "$policy" >"$2.policy"
            fi ;;
        start) echo active >"$2.state" ;;
        is-active) test "$(cat "$3.state")" = active ;;
        *) exit 2 ;;
    esac
}
"""


@unittest.skipUnless(sys.platform.startswith('linux'), 'Debian/Ubuntu installer uses GNU mv')
class BridgeUpgradeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'admin').mkdir()
        (self.root / 'addon').touch()
        self.plan = self.root / 'etc/bridge-upgrade-test'

    def invoke(self, command, success=True):
        code, sep, _ = INSTALLER.read_text().partition('\nmain() {')
        self.assertTrue(sep)
        proc = subprocess.run(['sh', '-s'], cwd=self.root, input=code + HARNESS + command + '\n',
                              text=True, capture_output=True)
        self.assertEqual(proc.returncode == 0, success, proc.stderr)

    def test_read_only_setup_check_retries_only_for_lock_contention(self):
        cli = self.root / 'kura-agent-setup'
        cli.write_text("""#!/bin/sh
test "$1" = check || exit 2
echo check >>count
if [ ! -f seen ]; then
    touch seen
    echo 'Native agent setup refused: BUSY: preserve the original native setup operation' >&2
    exit 1
fi
""")
        cli.chmod(0o755)
        self.invoke('PATH="$PWD:$PATH"; verify_native')
        self.assertEqual((self.root / 'count').read_text().splitlines(), ['check', 'check'])
        cli.write_text('#!/bin/sh\necho failure >>rejected; echo "unsafe program" >&2; exit 1\n')
        self.invoke('PATH="$PWD:$PATH"; verify_native', success=False)
        self.assertEqual((self.root / 'rejected').read_text().splitlines(), ['failure'])

    def units(self, values):
        for name, value in zip(UNITS, values):
            policy, state = value.split()
            (self.root / (name + '.policy')).write_text(policy)
            (self.root / (name + '.state')).write_text(state)

    def replace(self, initial):
        self.units(initial)
        self.invoke('remember_bridge')
        (self.root / 'addon').unlink()
        self.units(['disabled inactive'] * 3)

    def check(self, expected):
        for name, value in zip(UNITS, expected):
            fields = [(self.root / (name + ext)).read_text().strip() for ext in ('.policy', '.state')]
            self.assertEqual(' '.join(fields), value, name)
        self.assertFalse(self.plan.exists())

    def test_upgrade_uses_verified_incoming_admin_before_stopping_any_service(self):
        script = INSTALLER.read_text()
        self.assertNotIn('python', script.lower())
        self.assertNotIn('runtime_setup.py', script)
        self.assertLess(script.index('init=$("$controller" native initialization-id)'), script.index('systemctl stop kura.service'))
        self.assertIn('"$controller" native "$@"', script)
        self.invoke('dpkg-deb() { :; }; upgrade_native', success=False)
        self.assertFalse((self.root / 'actions').exists())

    def test_previously_enabled(self):
        initial = ['enabled active'] * 3
        self.replace(initial)
        self.invoke('restore_bridge')
        self.check(initial)

    def test_boot_and_runtime_are_independent(self):
        initial = ['disabled active', 'enabled inactive', 'disabled inactive']
        self.replace(initial)
        self.invoke('restore_bridge')
        self.check(initial)

    def test_runtime_and_masks(self):
        initial = ['enabled-runtime active', 'masked inactive', 'masked-runtime inactive']
        self.replace(initial)
        self.invoke('restore_bridge')
        self.check(initial)

    def test_missing_observer_and_no_addon(self):
        self.replace(['enabled active', 'disabled inactive'])
        self.invoke('restore_bridge')
        self.check(['enabled active', 'disabled inactive', 'disabled inactive'])
        (self.root / 'actions').unlink()
        self.invoke('remember_bridge; restore_bridge')
        self.assertFalse((self.root / 'actions').exists())

    def test_pending_maintenance_then_retry(self):
        initial = ['enabled active', 'disabled inactive', 'enabled active']
        self.replace(initial)
        marker = self.root / 'admin/.source-update-pending.json'
        marker.touch()
        self.invoke('restore_bridge', success=False)
        self.assertTrue(self.plan.exists())
        marker.unlink()
        (self.root / 'fail').touch()
        self.invoke('restore_bridge', success=False)
        self.assertTrue(self.plan.exists())
        (self.root / 'fail').unlink()
        self.invoke('restore_bridge')
        self.check(initial)

    def test_unknown_unit_state_aborts_capture(self):
        self.units(['enabled active', 'unknown inactive'])
        self.invoke('remember_bridge', success=False)
        self.assertFalse(self.plan.exists())

    def test_retry_rejects_unrelated_units(self):
        self.plan.parent.mkdir()
        self.plan.write_text('other.service enabled yes\n')
        self.invoke('restore_bridge', success=False)
        self.assertFalse((self.root / 'actions').exists())
        self.assertTrue(self.plan.exists())


if __name__ == '__main__':
    unittest.main()
