import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
import xml.etree.ElementTree as ET
import zipfile

root = Path(__file__).resolve().parent.parent
artifacts = root / "artifacts"
wires, = artifacts.glob("kura-wires*.deb")
core, = artifacts.glob("*arm64.deb")
dp, = artifacts.glob("*.dp")
old, = (root.parent / "wire-asset-prepared-r148/artifacts").glob("*.deb")
def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
def payload(deb):
    found = {}
    with subprocess.Popen(["ar","-p",deb,"data.tar.gz"], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|gz") as tar:
            for item in tar:
                if item.isfile() and item.name.endswith(".jar") and any(
                        s in Path(item.name).name for s in ("org.eclipse.kura.script.provider", "org.eclipse.kura.wire.script.tools")):
                    data = tar.extractfile(item).read()
                    print("MEMBER",item.name,hashlib.sha256(data).hexdigest())
                    found[item.name] = data
        proc.stdout.read()
        assert proc.wait() == 0
    return found
for file in (old, core, wires, dp):
    print("ARTIFACT",file.name,file.stat().st_size,digest(file))
for deb,role in ((old,"old-wires"),(core,"core"),(wires,"wires")):
    members=payload(deb)
    engines=[p for p in members if "org.eclipse.kura.script.provider" in p]
    if role=="old-wires":
        assert len(engines)==1 and "/siblings/wires/4s/" in engines[0]
    elif role=="core":
        assert len(engines)==1 and "/plugins/4s/" in engines[0]
        with zipfile.ZipFile(io.BytesIO(members[engines[0]])) as z:
            assert "org/eclipse/kura/script/wire/WireScriptEngine.class" in z.namelist()
        dest,=(root/"build/kura/kura/org.eclipse.kura.script.provider/target").glob("*.jar")
        assert digest(dest)==hashlib.sha256(members[engines[0]]).hexdigest()
    else:
        assert not engines and len(members)==1
        packaged=next(iter(members.values()))
        with zipfile.ZipFile(io.BytesIO(packaged)) as z:
            assert not any(x.endswith(("EngineProvider.class","WireScriptEngine.class",".jar")) for x in z.namelist())
            mf=z.read("META-INF/MANIFEST.MF").decode().replace("\r\n ","")
            assert 'org.eclipse.kura.script.wire;version="[1.0,2.0)"' in mf and 'org.graalvm.polyglot' not in mf
            assert all(any(n.endswith(x+"Component.class") for n in z.namelist()) for x in ("Filter","Conditional"))
        with zipfile.ZipFile(dp) as z:
            assert not any("org.eclipse.kura.script.provider" in n for n in z.namelist())
            path,=(n for n in z.namelist() if n.startswith("org.eclipse.kura.wire.script.tools_"))
            assert z.read(path)==packaged
counts = {k:0 for k in ["tests","failures","errors","skipped"]}
for file in (root/"build/kura-wires").glob("bundles/*/target/surefire-reports/TEST-*.xml"):
    suite = ET.parse(file).getroot()
    for k in counts: counts[k] += int(suite.get(k,0))
print("WIRES SUITE",counts)
assert counts['tests'] > 0 and sum(v for k,v in counts.items() if k!='tests')==0
print("Wires DEB reduction (bytes)",old.stat().st_size-wires.stat().st_size)
