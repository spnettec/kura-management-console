import concurrent.futures
import json
import hashlib
import ssl
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid
import time

from enrollment_evidence import check_cohort, leaf_identity
from gateway_status import GATEWAYS, online_gateways
from stage_packages import PACKAGE_KEYS, digest, publish

HERE = Path(__file__).resolve().parent


class ReleaseEvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def enrollment_fixture(self, shared_key=False):
        def openssl(*args):
            subprocess.run(['openssl', *args], cwd=self.root, check=True, capture_output=True)
        pki = self.root / 'pki'
        pki.mkdir()
        ca = pki / 'client-ca.pem'
        openssl('req','-new','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256',
                '-nodes','-keyout','ca.key','-out',ca,'-subj','/CN=Evidence Test CA',
                '-addext','basicConstraints=critical,CA:TRUE','-days','2')
        (pki/'server-ca.pem').write_bytes(ca.read_bytes())
        ca_sha = hashlib.sha256(ca.read_bytes()).hexdigest()
        (self.root/'extensions').write_text('basicConstraints=critical,CA:FALSE\nextendedKeyUsage=clientAuth\n')
        rows = []
        for gw in GATEWAYS:
            work = self.root / 'gw' / gw
            work.mkdir(parents=True)
            key = self.root / ('shared.key' if shared_key else gw + '.key')
            if not key.exists():
                openssl('genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:P-256','-out',key)
            openssl('req','-new','-key',key,'-subj','/CN='+gw,'-out',work/'gateway.csr')
            openssl('x509','-req','-in',work/'gateway.csr','-CA',ca,'-CAkey','ca.key',
                    '-CAcreateserial','-days','1','-extfile','extensions','-out',work/'leaf.pem')
            (work/'request-id').write_text(str(uuid.uuid4()))
            request, spki, cert = leaf_identity(work, gw, ca)
            record = dict(id=gw, bindingGeneration=1, certificateSha256=cert)
            (work/'registration.json').write_text(json.dumps(dict(registerStatus=201,readStatus=200,
                                                                  onlineBeforeBind=False,receipt=record)))
            (work/'online.json').write_text(json.dumps(dict(record,online=True,kuraAvailable=True)))
            expiry = subprocess.check_output(['openssl','x509','-in',work/'leaf.pem','-noout','-enddate'],text=True)
            utc = datetime.fromtimestamp(ssl.cert_time_to_seconds(expiry.strip().split('=',1)[1]),timezone.utc)
            raw = json.dumps(dict(schema='yofc.kura.remote.certificates.v1', requestId=request, gatewayId=gw,
                                  endpoint='https://localhost:18444', publicKeySha256=spki, clientCertificateSha256=cert,
                                  issuerCaSha256=ca_sha, consoleCaSha256=ca_sha,
                                  notAfter=utc.strftime('%Y-%m-%dT%H:%M:%SZ'))).encode()
            (work/'staged-manifest.json').write_bytes(raw)
            bind = 'Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · ' + ' · '.join([request,hashlib.sha256(raw).hexdigest(),cert])
            (work/'bind.txt').write_text(bind)
            (work/'enrollment.json').write_text(json.dumps(dict(verifiedAt=int(time.time()),gateway=gw,
                requestId=request,spkiSha256=spki,certificateSha256=cert)))
            rows.append(['00:00:00','OK','enroll-'+gw,'Kura CSR '+request+' · '+bind])
        return rows

    def test_certificate_cohort_rejects_shared_key_with_distinct_valid_leaves(self):
        rows = self.enrollment_fixture(shared_key=True)
        self.assertTrue(any('same request, key or leaf' in e for e in check_cohort(self.root, GATEWAYS, rows)))

    def test_binding_proves_the_public_stage(self):
        rows = self.enrollment_fixture()
        gateway = GATEWAYS[0]
        work = self.root / 'gw' / gateway
        manifest = work / 'staged-manifest.json'
        original = manifest.read_bytes()
        bind = work / 'bind.txt'
        receipt = bind.read_text()
        self.assertEqual(check_cohort(self.root, GATEWAYS, rows), [])
        sha = hashlib.sha256(original).hexdigest()
        bind.write_text(receipt.replace(sha, 'f' * 64))
        self.assertTrue(any('binding receipt' in error for error in check_cohort(self.root, GATEWAYS, rows)))
        altered = json.loads(original)
        altered['consoleCaSha256'] = 'f' * 64
        manifest.write_text(json.dumps(altered))
        bind.write_text(receipt.replace(sha, hashlib.sha256(manifest.read_bytes()).hexdigest()))
        self.assertTrue(any('trust anchors' in error for error in check_cohort(self.root, GATEWAYS, rows)))
        manifest.unlink()
        self.assertTrue(any('staged-manifest.json' in error for error in check_cohort(self.root, GATEWAYS, rows)))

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
        check(1)  # Installation alone cannot certify current enrollment.
        for row in self.enrollment_fixture():
            text = ledger.read_text().replace(row[2] + '\tdone', row[2] + '\t' + row[3])
            ledger.write_text(text)
        check(0)
        snapshot_path = self.root / "gateway-manifest.json"
        snapshot_path.write_text(json.dumps({**manifest, "consoleEvidenceVersion": 1}))
        check(1)  # A new-format snapshot always requires image receipts.
        # Both terminal steps and the supplied manifest must match the observed image.
        legacy_steps = ledger.read_text()
        image = "sha256:" + "b" * 64
        center = {"image": image, "revision": "d" * 40}
        observed = {**center, "container": "a" * 64}
        ledger.write_text(legacy_steps.replace("\tconsole\tdone", "\tconsole\tdone consoleImage=" + image)
                          .replace("\tverify\tdone", "\tverify\tdone consoleImage=" + image))
        manifest["console"] = center
        file.write_text(json.dumps(manifest))
        (self.root / "gateway-manifest.json").write_text(json.dumps(manifest))
        for phase, value in (("release", center), ("started", observed), ("final", observed)):
            (self.root / f"console-{phase}.json").write_text(json.dumps(value))
        check(0)
        manifest["console"] = {**center, "revision": "e" * 40}
        file.write_text(json.dumps(manifest))
        check(1)
        manifest["console"] = center
        file.write_text(json.dumps(manifest))
        final = self.root / "console-final.json"
        final.write_text(json.dumps({**observed, "container": "b" * 64}))
        check(1)
        final.unlink()
        check(1)
        final.write_text(json.dumps(observed))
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
