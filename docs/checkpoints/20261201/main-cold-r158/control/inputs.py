from pathlib import Path
import sys,hashlib,subprocess
scene=Path(__file__).resolve().parents[1]
root=scene.parent
id=(scene/'evidence/id').read_text().strip()
rows=(root/'six-component-release-r155/evidence/inputs.tsv').read_text().splitlines()
for line in rows:
    name,sha,path,ref=line.split('\t')
    f=root/path
    assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()==sha
    subprocess.run(['docker','cp',str(f),id+':/srv/yofc-r158/packages/'+sha+'.deb'],check=True)
    subprocess.run(['docker','exec','-w','/srv/yofc-r158',id,'ln','packages/'+sha+'.deb',name+'.deb'],check=True)
    print(line)
