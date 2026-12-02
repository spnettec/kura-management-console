"""Put the formal Core runtime JARs ahead of the retained Maven cache."""
import hashlib
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

payloads, source, cache = map(Path, sys.argv[1:])
namespace = {'m': 'http://maven.apache.org/POM/4.0.0'}
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
for module in sorted((source/'kura').glob('org.eclipse.kura.*')):
    pom = module/'pom.xml'
    if not pom.is_file(): continue
    root = ET.parse(pom).getroot()
    artifact = root.findtext('m:artifactId', namespaces=namespace)
    version = root.findtext('m:version', namespaces=namespace)
    if not version or not artifact: continue
    filename = f'{artifact}-{version}.jar'
    copies = list(payloads.rglob(filename))
    if not copies: continue
    src = module/'target'/filename
    expected = digest(src)
    assert all(digest(p)==expected for p in copies), artifact
    dest = cache/'org/eclipse/kura'/artifact/version
    dest.mkdir(parents=True)
    shutil.copyfile(copies[0],dest/filename)
    shutil.copyfile(pom,dest/f'{artifact}-{version}.pom')
    assert digest(dest/filename)==expected
    print(artifact,version,expected,sep='\t')
