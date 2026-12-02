import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gateway_status import GATEWAYS, online_gateways
from stage_packages import PACKAGE_KEYS, digest, publish

HERE = Path(__file__).resolve().parent


class ReleaseEvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_staging_tracks_content_and_reuses_identical_bytes(self):
        packages = self.root / 'packages'
        packages.mkdir()
        source = self.root / 'agent.deb'
        source.write_bytes(b'old')
        first = publish(source, packages)
        source.write_bytes(b'new')
        os.utime(source, (1, 1))
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: publish(source, packages), range(8)))
        self.assertEqual(set(results), {digest(source)})
        self.assertNotEqual(first, results[0])
        self.assertEqual((packages / (first + '.deb')).read_bytes(), b'old')
        self.assertEqual(len(list(packages.iterdir())), 2)
        damaged = packages / (results[0] + '.deb')
        damaged.write_bytes(b'bad')
        with self.assertRaises(ValueError):
            publish(source, packages)
        self.assertEqual(damaged.read_bytes(), b'bad')

    def test_six_package_staging_uses_manifest_paths_and_pinned_hashes(self):
        manifest = {}
        for key in PACKAGE_KEYS:
            deb = self.root / (key + '.deb')
            deb.write_bytes(key.encode())
            manifest[key] = dict(deb=deb.name, sha256=digest(deb), revision='a' * 40)
        file = self.root / 'candidate.json'
        file.write_text(json.dumps(manifest))
        args = [sys.executable, '-B', HERE / 'stage_packages.py', self.root, '--manifest', file]
        staged = subprocess.run(args, text=True, capture_output=True, check=True)
        self.assertEqual(staged.stdout.split(), [manifest[key]['sha256'] for key in PACKAGE_KEYS])
        (self.root / 'wires.deb').write_bytes(b'other-version')
        self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
        del manifest['gwt']
        file.write_text(json.dumps(manifest))
        self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)

    def test_gateways_require_unique_identity_and_exact_status(self):
        rows = [f'{gw} online=True kuraAvailable=True agent=1' for gw in GATEWAYS]
        self.assertEqual(online_gateways(rows), set(GATEWAYS))
        self.assertFalse(online_gateways([rows[0]] * 4))
        self.assertEqual(online_gateways(rows + [rows[0].replace('online=True', 'online=False')]), set(GATEWAYS[1:]))
        self.assertEqual(online_gateways(rows[:-1] + [rows[-1].replace('Available=True', 'Available=Trueish')]), set(GATEWAYS[:-1]))

    def test_report_requires_actual_install_evidence_and_complete_steps(self):
        core, agent = 'a' * 64, 'b' * 64
        manifest = dict(core=dict(deb='core', sha256=core, revision='1' * 40),
                        agent=dict(deb='agent', sha256=agent, revision='2' * 40),
                        console=dict(image='console', revision='3' * 40))
        (self.root / 'manifest.json').write_text(json.dumps(manifest))
        (self.root / 'release-pair.txt').write_text(f'{core} {agent}\n')
        (self.root / 'verify.txt').write_text(''.join(f'{gw} online=True kuraAvailable=True\n' for gw in GATEWAYS))
        (self.root / 'transcript.log').write_text('ALL STEPS PASSED\n')
        logs = self.root / 'logs'
        logs.mkdir()
        steps = [(name, 'done') for name in ('wipe', 'ca', 'console')]
        for gw in GATEWAYS:
            (logs / f'install-{gw}.log').write_text(f'PACKAGE-PAIR core={core} agent={agent}\n')
            steps.extend([(f'install-{gw}', f'coreSha256={core} agentSha256={agent}'), (f'enroll-{gw}', 'done')])
        steps.append(('verify', 'done'))
        ledger = self.root / 'steps.tsv'
        ledger.write_text(''.join(f'00:00:00\tOK\t{name}\t{detail}\n' for name, detail in steps))
        cmd = [sys.executable, '-B', HERE / 'check-run.py', self.root, '--manifest', self.root / 'manifest.json']
        def check(expected):
            result = subprocess.run(cmd, text=True, capture_output=True)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        check(0)
        (self.root / 'verify.txt').write_text('yofc-gw-1 online=True kuraAvailable=True\n' * 4)
        check(1)
        (self.root / 'verify.txt').write_text(''.join(f'{gw} online=True kuraAvailable=True\n' for gw in GATEWAYS))
        manifest['agent']['sha256'] = 'c' * 64
        (self.root / 'manifest.json').write_text(json.dumps(manifest))
        check(1)
        manifest['agent']['sha256'] = agent
        (self.root / 'manifest.json').write_text(json.dumps(manifest))
        log = logs / 'install-yofc-gw-3.log'
        log.write_text(f'PACKAGE-PAIR core={core} agent={core}\n')
        check(1)
        with log.open('a') as stream:
            stream.write(f'PACKAGE-PAIR core={core} agent={agent}\n')
        check(1)
        log.write_text(f'PACKAGE-PAIR core={core} agent={agent}\n')
        complete = ledger.read_text()
        ledger.write_text(complete.replace('00:00:00\tOK\tconsole\tdone\n', ''))
        check(1)
        ledger.write_text(complete.replace(f'coreSha256={core} agentSha256={agent}', 'done'))
        (self.root / 'release-pair.txt').unlink()
        check(1)
        del cmd[-2:]  # The original deployment can still be reviewed on its own.
        check(0)

        # Six-component releases cannot be certified using just the old pair evidence.
        hashes = [core, agent, *[char * 64 for char in 'cdef']]
        for key, value in zip(PACKAGE_KEYS, hashes):
            manifest[key] = dict(deb=key, sha256=value, revision='1' * 40)
        file = self.root / 'manifest.json'
        file.write_text(json.dumps(manifest))
        cmd += ['--manifest', file]
        ledger.write_text(complete)
        check(1)
        (self.root / 'release-pair.txt').write_text(f'{core} {agent}\n')
        pin = self.root / 'release-packages.txt'
        pin.write_text(' '.join(hashes) + '\n')
        (self.root / 'gateway-manifest.json').write_text(json.dumps(manifest))
        addon_detail = ' addonSha256=' + ','.join(hashes[2:])
        ledger.write_text(complete.replace('agentSha256=' + agent, 'agentSha256=' + agent + addon_detail))
        receipt = 'PACKAGE-SET ' + ' '.join(hashes)
        for gw in GATEWAYS:
            (logs / f'install-{gw}.log').write_text(f'PACKAGE-PAIR core={core} agent={agent}\n{receipt}\n')
        check(0)
        pin.unlink()
        check(1)
        pin.write_text(' '.join(hashes) + '\n')
        manifest['wires']['sha256'] = '0' * 64
        file.write_text(json.dumps(manifest))
        check(1)
        manifest['wires']['sha256'] = hashes[-1]
        manifest['gwt']['revision'] = '9' * 40
        file.write_text(json.dumps(manifest))
        check(1)
        manifest['gwt']['revision'] = '1' * 40
        file.write_text(json.dumps(manifest))
        with log.open('a') as stream:
            stream.write(receipt.replace(hashes[-1], hashes[2]) + '\n')
        check(1)


if __name__ == '__main__':
    unittest.main()
