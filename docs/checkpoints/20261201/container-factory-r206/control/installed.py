from collections import defaultdict
from fnmatch import fnmatch
from pathlib import Path
import hashlib
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile


def tag(node):
    return node.tag.rsplit('}', 1)[-1]


def header_values(archive):
    raw = archive.read('META-INF/MANIFEST.MF').decode('utf-8').replace('\r\n', '\n').replace('\n ', '')
    return dict(line.split(': ', 1) for line in raw.split('\n\n', 1)[0].splitlines() if ': ' in line)


def declarations(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if 'META-INF/MANIFEST.MF' not in names:
            return
        headers = header_values(archive)
        patterns = [value.strip() for value in headers.get('Service-Component', '').split(',') if value.strip()]
        if not patterns:
            return
        designates = set()
        for name in names:
            if name.startswith('OSGI-INF/metatype/') and name.endswith('.xml'):
                source = ET.fromstring(archive.read(name))
                designates.update(node.get('factoryPid') for node in source.iter() if tag(node) == 'Designate' and node.get('factoryPid'))
        for name in names:
            if not any(fnmatch(name, pattern) for pattern in patterns):
                continue
            document = ET.fromstring(archive.read(name))
            for node in document.iter():
                if tag(node) != 'component' or node.get('factory') or node.get('immediate') == 'true':
                    continue
                if not any(tag(child) == 'service' for child in node):
                    continue
                pids = node.get('configuration-pid', node.get('name', '')).split()
                pids = [node.get('name', '') if pid == '$' else pid for pid in pids]
                for pid in sorted(designates.intersection(pids)):
                    implementation = next(child.get('class') for child in node if tag(child) == 'implementation')
                    row = [headers['Bundle-SymbolicName'].split(';')[0], pid, implementation, name]
                    print('DELAYED', *row, str(path), sep='\t')


roles = ['core', 'networking', 'gwt', 'deployment', 'wires', 'agent', 'container']
root = Path('/srv/yofc-r206')
seen = defaultdict(int)
for role in roles:
    deb = root / ('container-successor.deb' if role == 'container' else role + '.deb')
    with subprocess.Popen(['dpkg-deb', '--fsys-tarfile', deb], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode='r|') as archive:
            for entry in archive:
                path = Path('/') / entry.name.removeprefix('./')
                if not entry.isfile() or not (path.suffix == '.jar' or path.name in ('yofc-management-agent', 'runtime_setup.py')):
                    continue
                expected = hashlib.file_digest(archive.extractfile(entry), 'sha256').hexdigest()
                with path.open('rb') as src:
                    actual = hashlib.file_digest(src, 'sha256').hexdigest()
                assert not path.is_symlink() and actual == expected, path
                seen[role] += 1
                print('PAYLOAD', role, actual, path, sep='\t')
                if path.suffix == '.jar':
                    declarations(path)
        assert proc.wait() == 0
print('TOTALS', dict(seen), sep='\t')
assert set(seen) == set(roles)
