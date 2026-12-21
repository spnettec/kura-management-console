"""Exercise an isolated, disposable HTTPS center with its own SQLite database.

YOFC_JOIN_TEST points at the fixture containing server-ca.pem and admin.password.
This test creates two disabled gateway history records. Never run on a live database.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.request
import uuid


@unittest.skipUnless(os.getenv('YOFC_JOIN_TEST'), 'requires a disposable online enrollment fixture')
class JoinTests(unittest.TestCase):
    def setUp(self):
        directory = Path(os.environ['YOFC_JOIN_TEST'])
        self.origin = 'https://localhost:' + str(int(os.getenv('YOFC_JOIN_TEST_PORT', '39443')))
        self.tls = ssl.create_default_context(cafile=str(directory / 'server-ca.pem'))
        self.admin = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=self.tls),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.csrf = ''
        result = self.request('/auth/login', dict(username='admin', password=(directory / 'admin.password').read_text().strip()))
        self.csrf = result['csrf']

    def request(self, path, data=None, public=False, method=None):
        headers = {'Origin': self.origin, 'Content-Type': 'application/json'}
        if not public:
            headers['X-CSRF-Token'] = self.csrf
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                urllib.request.HTTPSHandler(context=self.tls)) if public else self.admin
        req = urllib.request.Request(self.origin + '/api/v1' + path,
                                     None if data is None else json.dumps(data).encode(), headers, method=method)
        with client.open(req, timeout=10) as resp:
            return json.load(resp)

    def deny(self, code, *args, **kwargs):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.request(*args, **kwargs)
        caught.exception.close()
        self.assertEqual(caught.exception.code, code)

    def test_join(self):
        self.deny(401, '/join', public=True)
        with tempfile.TemporaryDirectory() as tmp:
            keys = [Path(tmp) / str(index) for index in range(3)]
            csrs = [subprocess.check_output(['openssl', 'req', '-new', '-newkey', 'ec', '-nodes',
                    '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-keyout', key, '-subj', '/CN=ignored'],
                    stderr=subprocess.DEVNULL, text=True) for key in keys]
            def issue(reuse):
                return self.request('/join', dict(name='integration', reusable=reuse, minutes=15))
            single = issue(False)
            def register(index, grant=single):
                body = dict(authKey=grant['authKey'], csr=csrs[index], ip='192.0.2.12')
                try:
                    return self.request('/join/redeem', body, public=True)
                except urllib.error.HTTPError as error:
                    error.close()
                    if error.code != 403:
                        raise
                    return None
            with ThreadPoolExecutor(2) as workers:
                results = list(workers.map(register, (0, 1)))
            self.assertEqual(sum(bool(result) for result in results), 1)
            index = 0 if results[0] else 1
            first = results[index]
            self.assertEqual(register(index), first)
            listing = self.request('/join')
            self.assertNotIn('yfg_', json.dumps(listing))
            row = next(row for row in listing['items'] if row['id'] == single['id'])
            self.assertEqual(row['uses'], 1)
            reusable = issue(True)
            other = register(1-index, reusable)
            self.assertNotEqual(first['id'], other['id'])
            self.request('/join/' + reusable['id'], method='POST')
            self.assertIsNone(register(2, reusable))
            for item, key in [(first, keys[index]), (other, keys[1-index])]:
                identifier, cert = item['id'], item['certificatePem']
                self.assertEqual(uuid.UUID(identifier).version, 4)
                gateway = '/gateways/' + identifier
                self.assertEqual(self.request(gateway)['name'], '192.0.2.12')
                self.request(gateway + '/name', dict(name='workshop'), method='PUT')
                self.assertEqual(self.request(gateway)['name'], 'workshop')
                fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert)).hexdigest()
                msg = ('YOFC-GATEWAY-LEAVE-v1\n' + identifier + '\n' + fingerprint).encode()
                leave = dict(id=identifier, certificatePem=cert, signature='AA==')
                self.deny(403, '/join/leave', leave, public=True)
                self.assertTrue(self.request(gateway)['enabled'])
                sig = subprocess.check_output(['openssl', 'dgst', '-sha256', '-sign', key], input=msg)
                leave['signature'] = base64.b64encode(sig).decode()
                for _ in range(2):
                    self.request('/join/leave', leave, public=True)
                self.assertFalse(self.request(gateway)['enabled'])
            for grant in [single, reusable]:
                self.request('/join/' + grant['id'], method='DELETE')


if __name__ == '__main__':
    unittest.main()
