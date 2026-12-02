import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()

def file_sha(path):
    with Path(path).open("rb") as f:
        return digest(f)

root = Path("/srv/yofc-r158")
files = ("agent","core","networking","gwt","deployment","wires")
for label in files:
    deb = root/(label + ".deb")
    package = subprocess.check_output(["dpkg-deb","-f",deb,"Package"],text=True).strip()
    owned = set(subprocess.check_output(["dpkg-query","-L",package],text=True).splitlines())
    count = 0
    with subprocess.Popen(["dpkg-deb","--fsys-tarfile",deb],stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout,mode="r|") as archive:
            for ent in archive:
                if not ent.isfile():
                    continue
                path = "/" + ent.name.removeprefix("./")
                if not (path.endswith(".jar") or path in ("/usr/bin/yofc-management-agent",
                        "/usr/lib/kura-management-agent/runtime_setup.py")):
                    continue
                assert path in owned, path
                sha = digest(archive.extractfile(ent))
                assert Path(path).is_file() and file_sha(path) == sha, path
                print(package,sha,path,sep="\t")
                count += 1
        proc.stdout.read()
        assert proc.wait() == 0
    assert count > 0
    print("COUNT", package,count,sep="\t")
ready, = Path("/var/lib/kura-package-configure").glob("*/ready.json")
record=json.loads(ready.read_text())
assert record["phase"]=="ready" and ready.parent.name==record["maintenanceId"]
assert record["packageVersion"]==subprocess.check_output(["dpkg-query","-W","-f=${Version}","kura-core"],text=True)
assert file_sha("/var/lib/dpkg/info/kura-core.postinst")==record["postinstSha256"]
manifest = Path("/opt/eclipse/kura/libexec/key-backup/manifest.json")
assert file_sha(manifest)==record["manifestSha256"]
print("CORE_PACKAGE_READY", record["packageVersion"],record["postinstSha256"],record["manifestSha256"])
