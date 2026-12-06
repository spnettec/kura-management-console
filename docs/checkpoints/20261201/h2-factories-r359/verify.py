#!/usr/bin/env python3
"""R359: the two H2 factories shipped in the release Core were exercised on the release set: a H2DbService instance
with an in-memory database, used from inside the JVM by a fixture bundle and from outside over a H2DbServer TCP
instance by the H2 Shell; across a Kura restart and a container cold boot; then deleted. Read-only."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')


def log(name):
    return open(os.path.join(ev, name), encoding='utf-8').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
not_ok = {label for label, rc in rows if rc != '0'}
assert not_ok == {'installed-main', 'h2-create', 'h2-verify-created', 'h2-verify-created-2', 'h2-verify-fixture',
                  'h2-inproc-exercise', 'h2-inproc-exercise-2'}, not_ok
assert sum(1 for label, _ in rows if label == 'h2-create') == 3 and sum(1 for label, _ in rows if label == 'h2-inproc-exercise') == 1
passed = [label for label, rc in rows if rc == '0']
for step in ['protected-before', 'create', 'stage', 'install', 'installed-main-2', 'h2-verify-created-3', 'h2-hosts',
             'h2-touch-server', 'h2-fixture', 'h2-verify-fixture-2', 'h2-inproc-exercise-3', 'h2-tcp', 'h2-inproc-read',
             'h2-after-restart', 'h2-inproc-activate-after-restart', 'h2-select-empty-after-restart',
             'main-after-restart', 'cold-boot-check', 'h2-hosts-after-cold', 'h2-touch-server-after-cold',
             'h2-after-cold', 'h2-inproc-activate-after-cold', 'h2-select-empty-after-cold', 'main-after-cold',
             'h2-delete', 'main-after-delete', 'park', 'protected-after']:
    assert passed.count(step) == 1, step

created = content('h2-verify-created-3', ["'db.connector.url': 'jdbc:h2:mem:r359'", "'db.user': 'SA'",
                                          "'db.server.enabled': True", "'db.server.type': 'TCP'",
                                          "'-tcpPort 9123 -tcpAllowOthers -ifExists'",
                                          'both instances are registered with the submitted and default values, and tracked as ConfigurableComponents',
                                          'Failed to start server',
                                          'activations of the in-memory instance so far: 0'])
content('h2-hosts', ['127.0.1.1'])
content('h2-touch-server', ['touch-server\t200', 'port 9123 is listened on by the Kura JVM', 'Starting DB server...done'])
content('h2-verify-fixture-2', ["'name': 'test.r359.h2-probe'", "'state': 'ACTIVE'", 'port 9123 is listened on by the Kura JVM'])
exercise = content('h2-inproc-exercise-3', ['provider bundle: org.eclipse.kura.db.h2db.provider; operation: exercise',
                                            'row: 2|written inside the JVM via H2DbService',
                                            'Opening database with url: jdbc:h2:mem:r359'])
tcp = content('h2-tcp', ['port 9123 is listened on by the Kura JVM', '2  | written inside the JVM via H2DbService',
                         '3  | written from outside the JVM over TCP', '(2 rows, 2 ms)',
                         'Database "mem:r359-not-created" not found',
                         'a client outside the JVM read the row written inside, added one of its own, and was refused'])
content('h2-inproc-read', ['operation: read', 'row: 2|written inside the JVM via H2DbService',
                           'row: 3|written from outside the JVM over TCP'])
for what in ('restart', 'cold'):
    text = content('h2-after-%s' % what, ['both instances are still registered', 'port 9123 is listened on by the Kura JVM',
                                           'Database "mem:r359" not found',
                                           'after %s the server is back' % what])
    content('h2-inproc-activate-after-%s' % what, ['operation: activate', 'Opening database with url: jdbc:h2:mem:r359'])
    content('h2-select-empty-after-%s' % what, ['port 9123 is listened on by the Kura JVM',
                                                'Table "R359_INPROC" not found (this database is empty)',
                                                'the in-memory database of the instance exists and is empty'])
content('h2-hosts-after-cold', ['127.0.1.1'])
content('cold-boot-check', ['host name resolvable before the fixture adds it again: no'])
content('h2-touch-server-after-cold', ['touch-server\t200', 'Starting DB server...done'])
content('h2-delete', ['delete\t200', 'both instances are gone', 'port 9123 is closed'])
for step in ('installed-main-2', 'main-after-restart', 'main-after-cold', 'main-after-delete'):
    content(step, ['Recovery HTTPS 200', 'Java Main '])
content('container-removed', ['removed container yofc-h2-factories-r359-20261207', 'orbstack VMs identical', 'parallels VMs identical'])
assert "'db.server.enabled': True" in created and 'Opening database' in exercise

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R359: on the release set, an in-memory H2DbService instance and a H2DbServer TCP instance were created through '
      'the product REST and verified from inside and outside the JVM, across a Kura restart and a container cold boot, '
      'then deleted; 6/12')
