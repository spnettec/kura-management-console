from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import subprocess as sp, tarfile, sys
r=Path(sys.argv[1]); deb=Path(sys.argv[2])
def digest(b): return sha256(b).hexdigest()
records={}
with sp.Popen(['ar','-p',deb,'data.tar.gz'],stdout=sp.PIPE) as a:
    with tarfile.open(fileobj=a.stdout,mode='r|gz') as t:
        for item in t:
            name=item.name
            if not item.isfile() or not name.endswith('.jar'):continue
            for typ in ['org.eclipse.kura.api','org.eclipse.kura.core.configuration']:
                if Path(name).name != typ+'-3.0.0-SNAPSHOT.jar':continue
                data=t.extractfile(item).read()
                h=digest(data)
                assert h==digest((r/'maven/org/eclipse/kura'/typ/'3.0.0-SNAPSHOT'/Path(name).name).read_bytes())
                if typ.endswith('.api'):
                    assert h=='5e95306f762aff2d260069608a671b6a3ba3edc7759b4844d5c6d0a1fe9682c6'
                else:
                    assert h!= 'cd4aab0a95153f91a276f202c1c71df8e4c18391347fa2277c39388b2777d82c'
                    cls='org/eclipse/kura/core/configuration/ConfigurationServiceAuditFacade.class'
                    with ZipFile(BytesIO(data)) as jar:
                        assert jar.read(cls)==(r/'source/kura/kura'/typ/'target/classes'/cls).read_bytes()
                suffix=name.split('_linux/',1)[1]
                records[suffix]=h
    a.stdout.read(); assert a.wait()==0
assert len(records)==4
for suffix,h in sorted(records.items()): print(h,'/opt/eclipse/kura/'+suffix,sep='  ')
