"""Run the delivered shell functions with real OpenSSL and no root privileges."""
import base64
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest


SOURCE = (Path(__file__).resolve().parents[1] / 'crates/console/src/installer.sh').read_text()
PRELUDE, START, MAIN = SOURCE.partition('\nmain() {')
HARNESS = r"""
config=$PWD/config
tmp=$PWD/tmp
origin=https://example.invalid
curl() {
    echo fetch >>activity
    while [ "$1" != -o ]; do url=$1; shift; done
    cp "release/${url##*/}" "$2"
}
PATH="$PWD:$PATH"
"""
INSPECT = """#!/bin/sh
echo inspect >>activity
case "$3" in
    Architecture) echo arm64 ;;
    Package) case "$2" in */logs.deb) echo kura-management-agent-logs;; *) echo kura-management-agent;; esac ;;
esac
"""


class InstallerSignatureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ('config', 'tmp', 'release'):
            (self.root / folder).mkdir()
        inspector = self.root / 'dpkg-deb'
        inspector.write_text(INSPECT)
        inspector.chmod(0o700)
        self.pin = self.root / 'config/agent-update.pem'
        self.activity = self.root / 'activity'
        self.assertTrue(START)
        self.assertLess(MAIN.index('\n    release_key\n'), MAIN.index('fetch agent'))
        self.assertLess(MAIN.index('fetch logs'), MAIN.index('upgrade_native'))

    def run_installer(self, pub=b'', artifact='agent', ok=False):
        data = (self.root / 'release' / (artifact + '.deb'))
        if not data.exists():
            data.write_bytes(artifact.encode())
        package = 'kura-management-agent' + ('-logs' if artifact == 'logs' else '')
        code = PRELUDE.replace('@UPDATE_KEY@', base64.b64encode(pub).decode()).replace('@ARCH@', 'arm64')
        code += HARNESS + '\nrelease_key\nfetch %s %s %s\n' % (
            artifact, hashlib.sha256(data.read_bytes()).hexdigest(), package)
        self.activity.unlink(missing_ok=True)
        result = subprocess.run(['sh', '-s'], cwd=self.root, input=code, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return self.activity.read_text() if self.activity.exists() else ''

    def test_existing_pin_cannot_be_ignored_or_replaced(self):
        self.pin.write_bytes(b'original')
        self.assertEqual(self.run_installer(), '')
        self.assertEqual(self.run_installer(b'replacement'), '')
        self.assertEqual(self.pin.read_bytes(), b'original')
        self.pin.unlink()
        self.pin.symlink_to('absent')
        self.assertEqual(self.run_installer(), '')
        self.assertEqual(self.run_installer(b'key'), '')

    def test_intentionally_unsigned_first_install(self):
        self.assertIn('inspect', self.run_installer(ok=True))

    def test_both_packages_verified_before_control_is_read(self):
        secret = self.root / 'private.pem'
        subprocess.run(['openssl', 'ecparam', '-name', 'prime256v1', '-genkey', '-noout',
                        '-out', secret], check=True)
        pub = subprocess.check_output(['openssl', 'pkey', '-in', secret, '-pubout'])
        self.pin.write_bytes(pub)
        for artifact in ('agent', 'logs'):
            deb = self.root / 'release' / (artifact + '.deb')
            sig = deb.with_suffix('.sig')
            deb.write_bytes(artifact.encode())
            subprocess.run(['openssl', 'dgst', '-sha256', '-sign', secret,
                            '-out', sig, deb], check=True)
            self.assertIn('inspect', self.run_installer(pub, artifact, True))
            # The untrusted center can also supply the altered file's new SHA-256.
            deb.write_bytes(b'changed')
            self.assertNotIn('inspect', self.run_installer(pub, artifact))
            sig.unlink()
            self.assertNotIn('inspect', self.run_installer(pub, artifact))


if __name__ == '__main__':
    unittest.main()
