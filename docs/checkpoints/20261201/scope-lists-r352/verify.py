#!/usr/bin/env python3
"""R352: scope inventories for parents 7, 8 and 9. Read-only. Checks that every evidenced row points at an
existing checkpoint, that the release Core deb carries one database provider, that no retained deb carries
SQLite/SQLCipher, and that the recorded files are intact. No runtime claim and no sign-off."""
import collections
import csv
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
base = os.path.normpath(os.path.join(here, '..'))
ALLOWED = {'已实证', '已实证-处置待核定', '待核定', '外部延期', '历史缺口'}


def evidence(name):
    return open(os.path.join(here, 'evidence', name), encoding='utf-8').read()


def table(name):
    rows = list(csv.DictReader(open(os.path.join(here, 'evidence', name), encoding='utf-8', newline=''), delimiter='\t'))
    counts = collections.Counter()
    for row in rows:
        status = row['状态']
        assert status in ALLOWED, (name, status)
        counts[status] += 1
        refs = [r for r in row['证据'].split(';') if r != '-']
        assert status.startswith('已实证') == bool(refs), (name, row)
        for ref in refs:
            path = os.path.join(base, ref)
            assert ' ' not in ref and (os.path.isfile(path) or os.path.isfile(os.path.join(path, 'README.md'))), (name, ref)
    return counts


c7 = table('r352-parent7-fault-states.tsv')
c8 = table('r352-parent8-generations.tsv')
c9 = table('r352-parent9-storage-launchers.tsv')
assert c7 == {'已实证': 23, '已实证-处置待核定': 1, '待核定': 3, '外部延期': 2, '历史缺口': 3}, c7
assert c8 == {'已实证': 8, '外部延期': 1, '待核定': 3}, c8
assert c9 == {'已实证': 10, '待核定': 3, '历史缺口': 1}, c9

db = evidence('r352-release-core-db.txt')
assert 'sha256: 563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa' in db
assert 'plugin jars: 215' in db and 'database-related jars (2):' in db
assert 'h2-2.3.232.jar' in db and 'org.eclipse.kura.db.h2db.provider-1.0.0-SNAPSHOT.jar' in db
assert 'jars whose name contains sqlite or sqlcipher: none' in db
assert 'factory pid: org.eclipse.kura.core.db.H2DbService' in db
assert 'factory pid: org.eclipse.kura.core.db.H2DbServer' in db
assert 'default db.connector.url = jdbc:h2:mem:kuradb' in db

scan = evidence('r352-deb-scan.txt')
assert 'scanned unique debs (package name, git timestamp ignored): 116' in scan
assert 'jars whose name contains sqlite or sqlcipher: none' in scan
assert 'org.eclipse.kura.db.sqlite.provider' in scan and 'sqlcipher' in scan

readme = open(os.path.join(here, 'README.md'), encoding='utf-8').read()
for needle in ('32 项：已实证 23、已实证但处置待核定 1、待核定 3、外部延期 2、历史缺口 3',
               '12 项：已实证 8、外部延期 1、待核定 3', '14 项：已实证 10、待核定 3、历史缺口 1',
               '215', '116', '6/12', '不新增实机证据', '#7', '#8', '#9'):
    assert needle in readme, needle

for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R352: parent 7 lists 32 fault states (23 evidenced), parent 8 lists 12 generation rows (8 evidenced), '
      'parent 9 lists 14 storage/launcher rows (10 evidenced); release Core has the H2 provider only; '
      'no retained deb carries SQLite/SQLCipher; 6/12')
