#!/usr/bin/env python3
"""R352 side evidence: which locally retained packages carry SQLite/SQLCipher.

Depends on build artefacts that are kept on this machine and are not in Git, so this file cannot be
reproduced from the repository alone. Read-only: packages are listed, never installed.
"""
import glob
import hashlib
import io
import os
import re
import sys
import tarfile
import zipfile

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.normpath(os.path.join(here, '..', '..', '..', '..', '..'))
JAR = re.compile(r'\.jar$')


def ar_member(data):
    off = 8
    while off + 60 <= len(data):
        header = data[off:off + 60]
        name = header[:16].decode('ascii', 'replace').strip().rstrip('/')
        size = int(header[48:58].decode('ascii').strip())
        off += 60
        if name.startswith('data.tar'):
            return data[off:off + size]
        off += size + (size % 2)
    raise ValueError('no data.tar member')


def main():
    out = []
    unique = {}
    for path in sorted(glob.glob(os.path.join(root, '.management-restart-20261201', '**', 'artifacts', '*.deb'), recursive=True)):
        key = re.sub(r'~git\d+', '~git', os.path.basename(path))
        unique.setdefault(key, path)
    out.append('scanned unique debs (package name, git timestamp ignored): %d' % len(unique))
    out.append('source: .management-restart-20261201/**/artifacts/*.deb (local build artefacts, not in Git)')
    hits = []
    for key, path in sorted(unique.items()):
        data = open(path, 'rb').read()
        with tarfile.open(fileobj=io.BytesIO(ar_member(data)), mode='r:*') as tar:
            for name in tar.getnames():
                base = os.path.basename(name)
                if JAR.search(base) and re.search(r'(?i)sqlite|sqlcipher', base):
                    hits.append('%s: %s' % (os.path.basename(path), base))
    out.append('jars whose name contains sqlite or sqlcipher: %s' % (len(hits) if hits else 'none'))
    out += ['  ' + h for h in hits]
    dp = os.path.join(root, '.management-restart-20261201', 'r017-sqlcipher-r177', 'artifacts', 'kura-sqlite-dp_6.0.0-SNAPSHOT.dp')
    out.append('SQLCipher deployment package (a Kura .dp, not a deb):')
    blob = open(dp, 'rb').read()
    out.append('  dp: ' + os.path.relpath(dp, root))
    out.append('  sha256: ' + hashlib.sha256(blob).hexdigest())
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            names = z.namelist()
            inside = [n for n in names if re.search(r'(?i)sqlite|sqlcipher', n)]
            out.append('  zip entries: %d; entries whose name contains sqlite or sqlcipher: %d' % (len(names), len(inside)))
            out += ['    ' + n for n in inside[:6]]
    except zipfile.BadZipFile:
        out.append('  not a zip archive')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    text = main()
    dest = os.path.join(here, 'evidence', 'r352-deb-scan.txt')
    if '--write' in sys.argv:
        open(dest, 'w', encoding='utf-8').write(text)
        print('wrote', os.path.relpath(dest, root))
    else:
        sys.stdout.write(text)
