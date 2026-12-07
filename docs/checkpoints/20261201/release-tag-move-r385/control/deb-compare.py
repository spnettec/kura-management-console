#!/usr/bin/env python3
# Compares two Debian packages file by file (lists, per-file SHA-256, and class entries of differing jars), the way
# R373 compared the Core debs.   deb-compare.py <new.deb> <release.deb> <output.txt>
import hashlib
import io
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile

new_path, old_path, out = map(pathlib.Path, sys.argv[1:4])


def members(deb):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['ar', 'x', str(deb.resolve())], cwd=tmp, check=True)
        data = next(p for p in pathlib.Path(tmp).iterdir() if p.name.startswith('data.tar'))
        with tarfile.open(data) as tar:
            files = {}
            for member in tar.getmembers():
                if member.isfile():
                    files[member.name] = (tar.extractfile(member).read(), oct(member.mode), member.uid, member.gid)
            return files


def digest(data):
    return hashlib.sha256(data).hexdigest()


lines = ['# deb comparison: %s (new) against %s (release)' % (new_path.name, old_path.name), '']
new, old = members(new_path), members(old_path)
only_new = sorted(set(new) - set(old)); only_old = sorted(set(old) - set(new))
lines.append('## File counts: new %d, release %d; only in new %d; only in release %d' % (len(new), len(old), len(only_new), len(only_old)))
for name in only_new:
    lines.append('   only in new: ' + name)
for name in only_old:
    lines.append('   only in release: ' + name)
same = [n for n in new if n in old and new[n][0] == old[n][0]]
differ = sorted(n for n in new if n in old and new[n][0] != old[n][0])
mode_differ = sorted(n for n in new if n in old and new[n][1:4] != old[n][1:4])
lines.append('')
lines.append('## Byte comparison: identical files %d; differing files %d (jar %d); mode/owner differences %d' % (len(same), len(differ), sum(1 for n in differ if n.endswith('.jar')), len(mode_differ)))
for name in differ:
    if not name.endswith('.jar'):
        lines.append('   non-jar differing: %s (new %s, release %s)' % (name, digest(new[name][0])[:16], digest(old[name][0])[:16]))
for name in mode_differ:
    lines.append('   mode/owner differing: %s new %s release %s' % (name, new[name][1:4], old[name][1:4]))
lines.append('')
lines.append('## Class-level comparison of the differing jars')
jars_with_class_changes = 0
for name in differ:
    if not name.endswith('.jar'):
        continue
    with zipfile.ZipFile(io.BytesIO(new[name][0])) as zn, zipfile.ZipFile(io.BytesIO(old[name][0])) as zo:
        cn = {i.filename: zn.read(i) for i in zn.infolist() if not i.is_dir()}
        co = {i.filename: zo.read(i) for i in zo.infolist() if not i.is_dir()}
    only_n = sorted(set(cn) - set(co)); only_o = sorted(set(co) - set(cn))
    changed = sorted(n for n in cn if n in co and cn[n] != co[n])
    non_manifest = [n for n in changed if not n.endswith('META-INF/MANIFEST.MF')]
    if non_manifest or only_n or only_o:
        jars_with_class_changes += 1
        lines.append('  %s' % name)
        lines.append('    entries only in new: %s' % only_n)
        lines.append('    entries only in release: %s' % only_o)
        lines.append('    entries whose bytes differ (excluding MANIFEST.MF): %s' % non_manifest)
lines.append('jars whose entries differ beyond MANIFEST.MF: %d of %d' % (jars_with_class_changes, sum(1 for n in differ if n.endswith('.jar'))))
text = '\n'.join(lines) + '\n'
out.write_text(text)
print(text)
