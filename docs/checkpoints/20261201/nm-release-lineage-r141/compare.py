"""Compare the control files, installed payload and nested JAR entries of two DEBs."""
import argparse
import hashlib
import io
import json
import pathlib
import subprocess
import tarfile
import zipfile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def zip_entries(data):
    entries = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for item in archive.infolist():
            if item.is_dir():
                continue
            content = archive.read(item)
            name = item.filename
            if name in entries:
                raise ValueError(f'duplicate ZIP member {name}')
            entries[name] = digest(content)
            if name.lower().endswith(('.jar', '.zip')) and zipfile.is_zipfile(io.BytesIO(content)):
                for inner, sha in zip_entries(content).items():
                    entries[f'{name}!/{inner}'] = sha
    return entries

def manifest(data):
    with zipfile.ZipFile(io.BytesIO(data)) as jar:
        if 'META-INF/MANIFEST.MF' not in jar.namelist():
            return {}
        raw = jar.read('META-INF/MANIFEST.MF').replace(b'\r\n', b'\n').replace(b'\n ', b'')
    # Preserve named sections and repeated fields in their original order.
    fields = {}
    for section, paragraph in enumerate(raw.split(b'\n\n')):
        for line in paragraph.splitlines():
            name, sep, value = line.partition(b': ')
            if not sep:
                raise ValueError(f'invalid JAR manifest line {name[:40]!r}')
            key = f'{section}/{name.decode("ascii")}'
            fields.setdefault(key, []).append(value.decode('utf-8'))
    return fields

def read_package(path):
    files = {}
    jars = {}
    headers = {}
    for section in ('control', 'data'):
        member = section + '.tar.gz'
        with subprocess.Popen(['ar','-p',path,member],stdout=subprocess.PIPE) as ar:
            with tarfile.open(fileobj=ar.stdout,mode='r|gz') as tar:
                for m in tar:
                    name = section + '/' + m.name.removeprefix('./')
                    if name in files:
                        raise ValueError(f'duplicate tar member {name}')
                    value = [m.type.decode('ascii'),m.mode,m.uid,m.gid,m.linkname]
                    if m.isfile():
                        data = tar.extractfile(m).read()
                        value.append(digest(data))
                        if name.lower().endswith('.jar'):
                            jars[name] = zip_entries(data)
                            headers[name] = manifest(data)
                    files[name] = value
            ar.stdout.read()
            if ar.wait():
                raise RuntimeError(f'cannot read {path}/{member}')
    return files, jars, headers

def differences(a,b):
    return {k:[a.get(k),b.get(k)] for k in sorted(a.keys() | b.keys()) if a.get(k)!=b.get(k)}

def compare(a,b):
    fa,ja,ha=a
    fb,jb,hb=b
    diff=differences(fa,fb)
    changed_entries={k:differences(ja.get(k,{}),jb.get(k,{})) for k in sorted(ja.keys()|jb.keys()) if k in diff}
    return dict(members=[len(fa),len(fb)],jars=[len(ja),len(jb)],memberDifferences=diff,
                changedArchiveEntries=changed_entries,
                manifestChanges={k:differences(ha.get(k,{}), hb.get(k,{})) for k in changed_entries})

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=pathlib.Path)
    parser.add_argument('packages',nargs='+',type=pathlib.Path)
    opts=parser.parse_args()
    previous=None
    for path in opts.packages:
        current=read_package(path)
        if previous is not None:
            result=compare(previous,current)
            target=opts.output/(prior.stem+'-to-'+path.stem+'.json')
            with target.open('x') as out:
                json.dump(result,out,sort_keys=True,indent=2)
                out.write('\n')
            entries=result['changedArchiveEntries']
            print(target.name,result['members'],result['jars'],'changed members',len(result['memberDifferences']),'changed JARs',len(entries),'changed JARs with different contents',sum(bool(v) for v in entries.values()),flush=True)
        previous=current
        prior=path
