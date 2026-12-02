import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
from xml.etree import ElementTree
import zipfile

root = Path(__file__).resolve().parents[1]
workspace = root.parents[1]
artifacts = root / "artifacts"
previous = root.parent / "wires-script-source-r151/artifacts"
engine = "org/eclipse/kura/script/wire/WireScriptEngine.class"
provider = "org.eclipse.kura.script.provider"
tools = "org.eclipse.kura.wire.script.tools"
def member(path, glob):
    path, = path.glob(glob)
    return path
def report(path):
    with path.open("rb") as data:
        print(hashlib.file_digest(data, "sha256").hexdigest(), path.name)
def deb_jars(path, prefix):
    blobs = {}
    with subprocess.Popen(["ar","-p",path,"data.tar.gz"],stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|gz") as tar:
            for item in tar:
                if item.isfile() and Path(item.name).name.startswith(prefix) and item.name.endswith(".jar"):
                    blobs[item.name] = tar.extractfile(item).read()
        proc.stdout.read()
        assert proc.wait() == 0
    return blobs

core = member(artifacts, "*.jar")
deb = member(artifacts, "*.deb")
dp = member(artifacts, "*.dp")
for artifact in (core, deb, dp):
    report(artifact)
with zipfile.ZipFile(core) as z:
    assert engine in z.namelist()
    assert not any("WireScriptEngineTest" in n for n in z.namelist())
    old_provider, = deb_jars(member(previous, "*arm64.deb"),provider).values()
    with zipfile.ZipFile(io.BytesIO(old_provider)) as old:
        assert old.read(engine) == z.read(engine)
assert not deb_jars(deb,provider)
new_tools, = deb_jars(deb,tools).values()
old_tools, = deb_jars(member(previous,"kura-wires*.deb"),tools).values()
with zipfile.ZipFile(dp) as z:
    assert not any(provider in n for n in z.namelist())
    entry, = (n for n in z.namelist() if n.startswith(tools+"_"))
    assert z.read(entry) == new_tools
with zipfile.ZipFile(io.BytesIO(new_tools)) as z, zipfile.ZipFile(io.BytesIO(old_tools)) as old:
    classes = {n for n in z.namelist() if n.endswith(".class")}
    assert classes and classes == {n for n in old.namelist() if n.endswith(".class")}
    assert all(z.read(n) == old.read(n) for n in classes)
    assert not any(n.endswith((".jar","/EngineProvider.class","/WireScriptEngine.class")) for n in z.namelist())
    assert 'org.eclipse.kura.script.wire;version="[1.0,2.0)"' in z.read("META-INF/MANIFEST.MF").decode().replace("\r\n ","")
    print("R151 bytecode matches: shared Core engine and all",len(classes),"Wires script classes")
wires = workspace/"kura-wires"
assert not list((wires/"distrib/target/plugins").glob(provider+"*.jar"))
assert not list((wires/("bundles/"+tools+"/target/classes")).rglob("EngineProvider.class"))
for name, files, expected in [
    ("Core", (workspace/("kura/kura/"+provider+"/target/surefire-reports")).glob("TEST-*.xml"),5),
    ("Wires", wires.glob("bundles/*/target/surefire-reports/TEST-*.xml"),394),
]:
    counts = dict.fromkeys(("tests","errors","failures","skipped"),0)
    for file in files:
        suite = ElementTree.parse(file).getroot()
        for key in counts:
            counts[key] += int(suite.get(key,0))
    print(name, counts)
    assert counts == dict(tests=expected, errors=0, failures=0, skipped=0)
