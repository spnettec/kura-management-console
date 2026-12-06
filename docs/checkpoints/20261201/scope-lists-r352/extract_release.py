#!/usr/bin/env python3
"""R352: list the database providers inside the release Core deb. Read-only, standard library only.

Reads the ar member data.tar.gz, lists the plugin jars whose name relates to a database, and prints the
ObjectClassDefinition ids of the H2 provider. Nothing is installed or executed from the package.
"""
import hashlib
import io
import os
import re
import sys
import tarfile
import zipfile

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.normpath(os.path.join(here, '..', '..', '..', '..', '..'))
DEFAULT = os.path.join(root, '.management-restart-20261201', 'nm-handback-dropin-r291', 'artifacts',
                       'kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb')
PLUGIN = re.compile(r'kura_[0-9.]+[-_a-zA-Z]*/plugins/[^/]+/[^/]+\.jar$')


def ar_members(data):
    assert data[:8] == b'!<arch>\n', 'not an ar archive'
    off = 8
    while off + 60 <= len(data):
        header = data[off:off + 60]
        name = header[:16].decode('ascii', 'replace').strip().rstrip('/')
        size = int(header[48:58].decode('ascii').strip())
        off += 60
        yield name, data[off:off + size]
        off += size + (size % 2)


def main(path):
    data = open(path, 'rb').read()
    members = dict(ar_members(data))
    member = next(n for n in members if n.startswith('data.tar'))
    out = ['deb: ' + os.path.basename(path), 'sha256: ' + hashlib.sha256(data).hexdigest(),
           'ar member: ' + member]
    plugins = []
    h2 = None
    with tarfile.open(fileobj=io.BytesIO(members[member]), mode='r:*') as tar:
        for entry in tar.getmembers():
            name = './' + entry.name.lstrip('./')
            if not PLUGIN.search(name):
                continue
            plugins.append(name)
            if 'org.eclipse.kura.db.' in name:
                h2 = (name, tar.extractfile(entry).read())
    out.append('plugin jars: %d' % len(plugins))
    db = [p for p in plugins if re.search(r'(?i)/(h2-|org\.eclipse\.kura\.db\.)', p)]
    out.append('database-related jars (%d):' % len(db))
    out += ['  ' + p for p in db]
    sqlite = [p for p in plugins if re.search(r'(?i)sqlite|sqlcipher', p)]
    out.append('jars whose name contains sqlite or sqlcipher: %s' % (len(sqlite) if sqlite else 'none'))
    out += ['  ' + p for p in sqlite]
    out.append('H2 provider metatype:')
    name, blob = h2
    out.append('  jar: ' + name)
    with zipfile.ZipFile(io.BytesIO(blob)) as jar:
        for xml in sorted(n for n in jar.namelist() if n.startswith('OSGI-INF/metatype/') and n.endswith('.xml')):
            text = jar.read(xml).decode('utf-8')
            pids = re.findall(r'<Designate[^>]*\bpid="([^"]+)"', text)
            ads = re.findall(r'<AD\s[^>]*\bid="([^"]+)"', text)
            defaults = re.findall(r'<AD\s[^>]*\bid="([^"]+)"[^>]*\bdefault="([^"]*)"', text)
            out.append('  %s' % xml)
            out.append('    factory pid: %s' % ', '.join(pids))
            out.append('    AD ids: %s' % ', '.join(ads))
            for key, value in defaults:
                if key == 'db.connector.url':
                    out.append('    default %s = %s' % (key, value))
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    positional = [a for a in sys.argv[1:] if not a.startswith('--')]
    target = positional[0] if positional else DEFAULT
    text = main(target)
    dest = os.path.join(here, 'evidence', 'r352-release-core-db.txt')
    if '--write' in sys.argv:
        open(dest, 'w', encoding='utf-8').write(text)
        print('wrote', os.path.relpath(dest, root))
    else:
        sys.stdout.write(text)
